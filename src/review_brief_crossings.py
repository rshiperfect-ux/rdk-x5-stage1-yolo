#!/usr/bin/env python3
"""Review detected short entries; missing detections cannot count as success."""
import argparse
import json
from pathlib import Path


def review(rows, alerts, planned=5):
    if len(rows) < 2:
        return dict(result='inconclusive', reason='Insufficient observations', episodes=[])
    times = [r['source_stamp_ns']/1e9 for r in rows]
    monotonic = all(b > a for a, b in zip(times, times[1:]))
    groups = []
    for i, row in enumerate(rows):
        inside = [t for t in row['tracks'] if t['inside']]
        if inside:
            if not groups or times[i]-times[groups[-1][-1]] >= 2:
                groups.append([])
            groups[-1].append(i)
    episodes = []
    for number, indexes in enumerate(groups, 1):
        first, last = indexes[0], indexes[-1]
        before = times[first]-(times[groups[number-2][-1]] if number > 1 else times[0])
        after = (times[groups[number][0]] if number < len(groups) else times[-1])-times[last]
        left = max((i for i, value in enumerate(times) if value <= times[first]-2), default=None)
        right = next((i for i, value in enumerate(times) if value >= times[last]+2), None)
        context = list(range(left, right+1)) if left is not None and right is not None else indexes
        gap = max((times[b]-times[a] for a, b in zip(context, context[1:])), default=0)
        tracks = [t for i in indexes for t in rows[i]['tracks'] if t['inside']]
        duration = times[last]-times[first]
        max_dwell = max(t['dwell_seconds'] for t in tracks)
        confirmed = any(t['confirmed'] for t in tracks)
        counts = [rows[i]['alert_count'] for i in context]
        qualifies = (monotonic and left is not None and right is not None and
                     before >= 2 and after >= 2 and gap <= .3 and
                     len(indexes) >= 3 and confirmed and .2 <= duration < 1.8 and max_dwell < 2)
        no_alert = len(set(counts)) == 1 and not any(
            times[first]-2 <= a['source_stamp_ns']/1e9 <= times[last]+2 for a in alerts)
        episodes.append(dict(number=number, source_start_ns=rows[first]['source_stamp_ns'],
                             source_end_ns=rows[last]['source_stamp_ns'],
                             detected_frames=len(indexes), confirmed=confirmed,
                             observed_inside_span_seconds=duration, maximum_tracker_dwell_seconds=max_dwell,
                             clear_before_seconds=before, clear_after_seconds=after,
                             maximum_context_frame_gap_seconds=gap,
                             qualifies_as_short_entry=qualifies, no_new_alert=no_alert,
                             result='pass' if qualifies and no_alert else 'fail' if qualifies else 'inconclusive'))
    complete = len(episodes) == planned and all(e['result'] == 'pass' for e in episodes)
    no_session_alert = not alerts and len({r['alert_count'] for r in rows}) == 1
    return dict(result='pass' if complete and no_session_alert else 'needs_review',
                planned_entries=planned, observed_episodes=len(episodes), episodes=episodes,
                source_timestamps_strictly_increasing=monotonic,
                alert_events=len(alerts), session_alert_count_unchanged=no_session_alert,
                scope='Detected durations, not physical onset times; operator confirmation is separate. '
                      'A pass requires confirmed detections, short observed spans, fresh context, and no alert.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    parser.add_argument('--planned', type=int, default=5)
    args = parser.parse_args()
    directory = Path(args.directory)
    rows = [json.loads(x) for x in (directory/'tracks.jsonl').read_text().splitlines()]
    alerts = [json.loads(x) for x in (directory/'alerts.jsonl').read_text().splitlines()]
    result = review(rows, alerts, args.planned)
    (directory/'reviewed_results.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
