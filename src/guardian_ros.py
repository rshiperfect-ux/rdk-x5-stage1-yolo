#!/usr/bin/env python3
"""ROS 2 prototype: compressed camera -> BPU detector -> CPU rules -> viewer.

Detection/result topics use versioned JSON in std_msgs/String for this first
integration. They are deliberately not advertised as vision_msgs interfaces.
"""
import argparse
import base64
import csv
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import io
import threading
import time
import urllib.request

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage
from std_msgs.msg import String
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue

from tracking_rules import GuardianRules


def publish_json(publisher, value):
    publisher.publish(String(data=json.dumps(value)))


class GuardianNode(Node):
    def __init__(self, role):
        super().__init__("guardian_" + role)
        self.role, self.frames, self.last_work = role, 0, 0.
        self.last_error = "Waiting for data"
        self.diagnostics = self.create_publisher(DiagnosticArray, "/diagnostics", 10)
        self.create_timer(1., self.health)

    def health(self):
        age = time.monotonic() - self.last_work if self.last_work else None
        item = DiagnosticStatus()
        item.name, item.hardware_id = self.get_name(), "RDK X5"
        item.level = DiagnosticStatus.OK if age is not None and age < 3 and not self.last_error else DiagnosticStatus.WARN
        item.message = "LIVE" if item.level == DiagnosticStatus.OK else (self.last_error or "STALE")
        item.values = [KeyValue(key="frames", value=str(self.frames)),
                       KeyValue(key="last_work_age_seconds", value=str(age)),
                       KeyValue(key="role", value=self.role)]
        msg = DiagnosticArray()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.status = [item]
        self.diagnostics.publish(msg)

    def worked(self):
        self.frames += 1
        self.last_work, self.last_error = time.monotonic(), ""


class CameraNode(GuardianNode):
    def __init__(self, source):
        super().__init__("camera")
        self.publisher = self.create_publisher(CompressedImage, "/guardian/camera/compressed", qos_profile_sensor_data)
        self.source, self.stop = source, threading.Event()
        self.worker = threading.Thread(target=self.receive, daemon=True)
        self.worker.start()

    def receive(self):
        while not self.stop.is_set():
            try:
                with urllib.request.urlopen(self.source, timeout=5) as response:
                    buffer = bytearray()
                    while not self.stop.is_set():
                        chunk = response.read1(65536)
                        if not chunk:
                            raise RuntimeError("Camera stream closed")
                        buffer.extend(chunk)
                        while True:
                            start = buffer.find(b"\xff\xd8")
                            end = buffer.find(b"\xff\xd9", max(start, 0))
                            if start < 0 or end < 0:
                                break
                            msg = CompressedImage()
                            msg.header.stamp = self.get_clock().now().to_msg()
                            msg.header.frame_id, msg.format = "camera_optical_frame", "jpeg"
                            msg.data = bytes(buffer[start:end + 2])
                            del buffer[:end + 2]
                            self.publisher.publish(msg)
                            self.worked()
                        if len(buffer) > 2 * 1024 * 1024:
                            raise RuntimeError("Oversized camera frame")
            except Exception as exc:
                self.last_error = str(exc)
                self.stop.wait(1)

    def destroy_node(self):
        self.stop.set()
        self.worker.join(timeout=6)
        return super().destroy_node()


class DetectorNode(GuardianNode):
    def __init__(self, model):
        super().__init__("detector")
        from bpu_detector import BpuDetector
        self.detector = BpuDetector(model)
        self.output = self.create_publisher(String, "/guardian/detections", 1)
        self.create_subscription(CompressedImage, "/guardian/camera/compressed", self.receive, qos_profile_sensor_data)

    def receive(self, msg):
        try:
            source_ns = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec
            if (self.get_clock().now().nanoseconds - source_ns) / 1e9 > .5:
                self.last_error = "Stale input frame dropped"
                return
            jpeg = bytes(msg.data)
            frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise RuntimeError("JPEG decoding failed")
            detections, inference_ms = self.detector.detect(frame)
            payload = dict(schema_version=1, frame=self.frames + 1, source_stamp_ns=source_ns,
                           width=frame.shape[1], height=frame.shape[0], detections=detections,
                           inference_ms=inference_ms, jpeg_base64=base64.b64encode(jpeg).decode("ascii"))
            publish_json(self.output, payload)
            self.worked()
        except Exception as exc:
            self.last_error = str(exc)
            self.get_logger().error(self.last_error)


class TrackerNode(GuardianNode):
    def __init__(self):
        super().__init__("tracker")
        self.rules, self.last_stamp = GuardianRules(), 0
        self.output = self.create_publisher(String, "/guardian/tracks", 1)
        self.alerts = self.create_publisher(String, "/guardian/alerts", 10)
        self.create_subscription(String, "/guardian/detections", self.receive, 1)

    def receive(self, msg):
        try:
            data = json.loads(msg.data)
            stamp = data["source_stamp_ns"]
            age = (self.get_clock().now().nanoseconds - stamp) / 1e9
            if stamp <= self.last_stamp or not 0 <= age < .5:
                self.last_error = "Stale or out-of-order detections dropped"
                return
            self.last_stamp = stamp
            tracks, events, zone_state = self.rules.update(data["detections"], stamp / 1e9,
                                                          data["width"], data["height"])
            data.update(tracks=tracks, zone_state=zone_state, zone=self.rules.zone,
                        alert_count=self.rules.alert_count, last_alert=self.rules.last_alert)
            for event in events:
                publish_json(self.alerts, dict(schema_version=1, source_stamp_ns=stamp, **event))
                self.get_logger().info("ALERT " + json.dumps(event))
            del data["detections"]
            publish_json(self.output, data)
            self.worked()
        except Exception as exc:
            self.last_error = str(exc)
            self.get_logger().error(self.last_error)


class ViewerNode(GuardianNode):
    def __init__(self):
        super().__init__("viewer")
        self.condition, self.jpeg, self.timings = threading.Condition(), None, deque(maxlen=120)
        self.samples = deque(maxlen=36000)
        self.metrics = dict(status="STALE", frames=0, fps=0., inference_ms=0., processing_ms=0.,
                            classes=[], track_ids=[], zone_state="STALE", alert_count=0,
                            last_alert=None, error="Waiting for ROS 2 tracks", ros2=True)
        self.output = self.create_publisher(String, "/guardian/status", 10)
        self.create_subscription(String, "/guardian/tracks", self.receive, 1)
        self.create_timer(1., self.report)

    def receive(self, msg):
        try:
            data = json.loads(msg.data)
            frame = cv2.imdecode(np.frombuffer(base64.b64decode(data["jpeg_base64"]), np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise RuntimeError("Cannot decode result frame")
            h, w = frame.shape[:2]
            color = (0, 0, 255) if data["zone_state"] == "ALERT" else (0, 255, 255)
            l, t, r, b = data["zone"]
            cv2.rectangle(frame, (int(l*w), int(t*h)), (int(r*w), int(b*h)), color, 2)
            for item in data["tracks"]:
                x1, y1, x2, y2 = map(int, item["bbox"])
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                label = f'#{item["id"]} {item["name"]} {item["score"]:.2f}'
                cv2.putText(frame, label, (max(0, x1), max(16, y1-6)), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 255, 0), 2)
            cv2.putText(frame, f'ROS 2 | BPU + CPU | frame {data["frame"]}', (10, 22), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 2)
            cv2.putText(frame, f'Zone {data["zone_state"]} | Alerts {data["alert_count"]}', (10, h-12), cv2.FONT_HERSHEY_SIMPLEX, .6, color, 2)
            ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if not ok:
                raise RuntimeError("Cannot encode result frame")
            completed = time.monotonic()
            self.timings.append(completed)
            fps = (len(self.timings)-1)/(self.timings[-1]-self.timings[0]) if len(self.timings)>1 else 0.
            self.worked()
            with self.condition:
                self.jpeg = encoded.tobytes()
                self.metrics.update(status="LIVE", frames=self.frames, fps=fps,
                                    inference_ms=data["inference_ms"],
                                    processing_ms=(self.get_clock().now().nanoseconds-data["source_stamp_ns"])/1e6,
                                    classes=sorted({t["name"] for t in data["tracks"]}),
                                    track_ids=[t["id"] for t in data["tracks"] if t["confirmed"]],
                                    zone_state=data["zone_state"], alert_count=data["alert_count"],
                                    last_alert=data["last_alert"], error="", source_frame=data["frame"])
                self.samples.append(dict(completed_monotonic=completed, frame=self.frames,
                                         source_frame=data["frame"], source_stamp_ns=data["source_stamp_ns"],
                                         inference_ms=data["inference_ms"],
                                         processing_ms=self.metrics["processing_ms"],
                                         alert_count=data["alert_count"]))
                self.condition.notify_all()
        except Exception as exc:
            self.last_error = str(exc)
            self.get_logger().error(self.last_error)

    def snapshot_status(self):
        with self.condition:
            data = dict(self.metrics)
            age = time.monotonic()-self.last_work if self.last_work else None
            data["frame_age_seconds"] = age
            data["server_monotonic"] = time.monotonic()
            if age is None or age > 3 or self.last_error:
                data.update(status="STALE", zone_state="STALE", error=self.last_error or "Old ROS output")
            return data

    def report(self):
        publish_json(self.output, self.snapshot_status())


def run_http(node, bind, port):
    # Reuse the already-verified preview layout while stating the active graph.
    from ai_live_preview import PAGE
    page = PAGE.decode("utf-8").replace("ต้นแบบนี้ยังไม่ได้เชื่อม ROS 2", "ROS 2: camera → detector → tracker → viewer").encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_data(self, data, mime):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/":
                self.send_data(page, "text/html; charset=utf-8")
            elif path == "/status.json":
                self.send_data(json.dumps(node.snapshot_status()).encode(), "application/json")
            elif path == "/snapshot.jpg":
                with node.condition:
                    jpeg, fresh = node.jpeg, node.last_work and time.monotonic()-node.last_work < 3
                if jpeg and fresh:
                    self.send_data(jpeg, "image/jpeg")
                else:
                    self.send_error(503)
            elif path == "/metrics.csv":
                with node.condition:
                    rows = list(node.samples)
                stream = io.StringIO()
                fields = ("completed_monotonic", "frame", "source_frame", "source_stamp_ns",
                          "inference_ms", "processing_ms", "alert_count")
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
                self.send_data(stream.getvalue().encode(), "text/csv; charset=utf-8")
            elif path == "/stream.mjpg":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                sequence = -1
                try:
                    while rclpy.ok():
                        with node.condition:
                            ready = node.condition.wait_for(lambda: node.jpeg is not None and
                                                            node.frames != sequence, timeout=5)
                            if not ready:
                                # Keep the browser connection open through an
                                # upstream outage; send no stale frames.
                                continue
                            if time.monotonic()-node.last_work > 3:
                                sequence = node.frames
                                continue
                            jpeg, sequence = node.jpeg, node.frames
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                         + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

    server = ThreadingHTTPServer((bind, port), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("camera", "detector", "tracker", "viewer"))
    parser.add_argument("--source", default="http://127.0.0.1:8080/stream.mjpg")
    parser.add_argument("--model", default="/app/pydev_demo/models/yolov5s_672x672_nv12.bin")
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8082)
    args, ros_args = parser.parse_known_args()
    rclpy.init(args=ros_args)
    factories = dict(camera=lambda: CameraNode(args.source), detector=lambda: DetectorNode(args.model),
                     tracker=TrackerNode, viewer=ViewerNode)
    node, server = None, None
    try:
        node = factories[args.role]()
        if args.role == "viewer":
            server = run_http(node, args.bind, args.port)
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if server:
            server.shutdown()
            server.server_close()
        if node:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
