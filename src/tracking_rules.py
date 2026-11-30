"""CPU-only short-lived IoU tracks and conservative rectangular dwell rules."""
from dataclasses import dataclass


def iou(a, b):
    intersection = max(0., min(a[2], b[2]) - max(a[0], b[0])) * max(
        0., min(a[3], b[3]) - max(a[1], b[1]))
    union = max(0., a[2] - a[0]) * max(0., a[3] - a[1]) + max(
        0., b[2] - b[0]) * max(0., b[3] - b[1]) - intersection
    return intersection / union if union > 0 else 0.


@dataclass
class Track:
    id: int
    name: str
    bbox: list
    score: float
    last_seen: float
    hits: int = 1
    entered_at: float | None = None
    fired: bool = False
    inside: bool = False


class GuardianRules:
    def __init__(self, dwell=2., classes=("cell phone",), threshold=.4,
                 zone=(.2, .1, .8, .95), expiry=1.5, grace=.35, min_hits=3,
                 clear_seconds=2.):
        if dwell <= 0 or not 0 < grace <= expiry or min_hits < 1 or clear_seconds <= 0:
            raise ValueError("Invalid tracking/dwell parameters")
        if not (0 <= zone[0] < zone[2] <= 1 and 0 <= zone[1] < zone[3] <= 1):
            raise ValueError("Zone must be a normalized rectangle")
        self.dwell, self.classes, self.threshold = dwell, set(classes), threshold
        self.zone, self.expiry, self.grace, self.min_hits = zone, expiry, grace, min_hits
        self.tracks, self.next_id, self.last_update = {}, 1, None
        self.alert_count, self.last_alert = 0, None
        self.clear_seconds, self.absent_since, self.zone_latched = clear_seconds, None, False

    def update(self, detections, now, width, height):
        if width <= 0 or height <= 0 or (self.last_update is not None and now < self.last_update):
            raise ValueError("Invalid size or non-monotonic frame timestamp")
        if self.last_update is not None and now - self.last_update > 1.:
            # Missing input is not evidence that an occupied zone became empty.
            self.absent_since = None
        self.last_update = now
        self.tracks = {i: t for i, t in self.tracks.items() if now - t.last_seen <= self.expiry}
        for t in self.tracks.values():
            if now - t.last_seen > self.grace:
                # A brief detection gap resets dwell confirmation, but must not
                # re-arm an already fired alert for the same surviving track.
                t.entered_at, t.hits = None, 0
        targets = [d for d in detections if d["name"] in self.classes and
                   d["score"] >= self.threshold]
        pairs = sorted(((iou(t.bbox, d["bbox"]), i, j)
                        for i, t in self.tracks.items() for j, d in enumerate(targets)
                        if t.name == d["name"]), reverse=True)
        assigned, used = {}, set()
        for overlap, track_id, index in pairs:
            if overlap >= .2 and track_id not in used and index not in assigned:
                assigned[index], used = track_id, used | {track_id}
        visible, events = [], []
        for index, detection in enumerate(targets):
            if index in assigned:
                t = self.tracks[assigned[index]]
                t.bbox, t.score, t.last_seen = list(detection["bbox"]), detection["score"], now
                t.hits += 1
            else:
                t = Track(self.next_id, detection["name"], list(detection["bbox"]),
                          detection["score"], now)
                self.tracks[t.id] = t
                self.next_id += 1
            center_x = (t.bbox[0] + t.bbox[2]) / (2 * width)
            center_y = (t.bbox[1] + t.bbox[3]) / (2 * height)
            t.inside = self.zone[0] <= center_x <= self.zone[2] and self.zone[1] <= center_y <= self.zone[3]
            if not t.inside:
                t.entered_at, t.fired = None, False
            elif t.entered_at is None:
                t.entered_at = now
            if t.inside and t.hits >= self.min_hits and not self.zone_latched and now - t.entered_at >= self.dwell:
                t.fired = True
                self.zone_latched = True
                self.alert_count += 1
                self.last_alert = dict(number=self.alert_count, track_id=t.id, name=t.name,
                                       elapsed_seconds=now - t.entered_at)
                events.append(dict(self.last_alert))
            visible.append(dict(id=t.id, name=t.name, bbox=t.bbox, score=t.score,
                                confirmed=t.hits >= self.min_hits, inside=t.inside,
                                dwell_seconds=now - t.entered_at if t.entered_at is not None else 0.,
                                alerted=self.zone_latched and t.inside))
        active = [t for t in visible if t["confirmed"] and t["inside"]]
        if any(t["inside"] for t in visible):
            self.absent_since = None
        else:
            if self.absent_since is None:
                self.absent_since = now
            if now - self.absent_since >= self.clear_seconds:
                self.zone_latched = False
        zone_state = ("ALERT" if self.zone_latched and active else
                      "HOLD" if self.zone_latched else "DWELL" if active else "CLEAR")
        return visible, events, zone_state
