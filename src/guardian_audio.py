#!/usr/bin/env python3
"""Optional microphone level/timing nodes. Start capture only with user consent.

Raw PCM exists only in process pipes and the current 100 ms memory block.
Only scalar level metadata is published. No raw audio is written to disk or ROS.
Application receipt stamps are not hardware-synchronized sensor timestamps.
"""
import argparse
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import subprocess
import threading
import time

from sensor_timing import pcm16_levels, nearest_camera


PAGE = """<!doctype html><html lang="th"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RDK X5 · ภาพและระดับเสียง</title>
<style>body{background:#111827;color:#f9fafb;font:18px sans-serif;max-width:850px;margin:32px auto;padding:16px}p{line-height:1.6}meter{width:100%;height:36px}pre{white-space:pre-wrap}</style>
<h1>ภาพและระดับเสียง</h1><p>หน้านี้แสดงเฉพาะระดับเสียงและเวลา ไม่มีการอัดเสียงหรือส่งเสียงดิบออกจากบอร์ด</p>
<p id="state">กำลังตรวจสถานะไมค์…</p><meter id="level" min="0" max="0.3" value="0"></meter>
<p id="detail"></p><p>เวลาที่เทียบคือเวลารับข้อมูลในโปรแกรม ไม่ใช่เวลาจากฮาร์ดแวร์เซนเซอร์โดยตรง</p>
<script>async function poll(){try{let s=await(await fetch('/status.json',{cache:'no-store'})).json();document.getElementById('state').textContent=s.audio_fresh?'ไมค์กำลังวัดระดับเสียง · ไม่อัดเสียง':'ยังไม่มีข้อมูลระดับเสียงสด';document.getElementById('level').value=s.rms||0;document.getElementById('detail').textContent=s.audio_fresh?`ระดับ ${s.rms.toFixed(4)} · ภาพ ${s.aligned?'มาในช่วงเวลาที่กำหนด':'ยังไม่ตรงช่วงเวลา'} · ระยะต่าง ${s.delta_ms===null?'—':s.delta_ms.toFixed(1)} ms`:''}catch(e){document.getElementById('state').textContent='ติดต่อระบบไม่ได้'}setTimeout(poll,250)}poll();</script>""".encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("capture", "align"))
    parser.add_argument("--device", default="plughw:CARD=webcam,DEV=0")
    parser.add_argument("--rate", type=int, default=16000)
    parser.add_argument("--threshold", type=float, default=.03)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8083)
    args = parser.parse_args()
    if not 8000 <= args.rate <= 48000 or not 0 < args.threshold < 1:
        parser.error("Use a supported sample rate and threshold between zero and one")
    import rclpy
    from rclpy.node import Node
    from rclpy.executors import ExternalShutdownException
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import CompressedImage
    from std_msgs.msg import String

    class AudioCapture(Node):
        def __init__(self):
            super().__init__("guardian_audio_level")
            self.publisher = self.create_publisher(String, "/guardian/audio/level", 5)
            self.stop, self.process, self.sequence = threading.Event(), None, 0
            self.worker = threading.Thread(target=self.receive, daemon=True)
            self.worker.start()

        def receive(self):
            size = (args.rate // 10) * 2
            while not self.stop.is_set():
                try:
                    self.process = subprocess.Popen(
                        ["arecord", "-q", "-D", args.device, "-f", "S16_LE", "-r", str(args.rate),
                         "-c", "1", "-t", "raw"], stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                    while not self.stop.is_set():
                        data = self.process.stdout.read(size)
                        if len(data) != size:
                            raise RuntimeError("Microphone stream closed; retrying")
                        end = self.get_clock().now().nanoseconds
                        levels = pcm16_levels(data)
                        self.sequence += 1
                        duration = levels["samples"] / args.rate
                        payload = dict(schema_version=1, sequence=self.sequence, sample_rate=args.rate,
                                       block_seconds=duration, block_end_receive_ns=end,
                                       estimated_block_start_ns=end-round(duration*1e9),
                                       active=levels["rms"] >= args.threshold,
                                       recording=False, timestamp_scope="application_receipt", **levels)
                        self.publisher.publish(String(data=json.dumps(payload)))
                except Exception as exc:
                    if not self.stop.is_set():
                        self.get_logger().warning(str(exc))
                finally:
                    if self.process is not None:
                        self.process.terminate()
                        try:
                            self.process.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            self.process.kill()
                            self.process.wait()
                        if self.process.stdout:
                            self.process.stdout.close()
                        self.process = None
                self.stop.wait(1)

        def destroy_node(self):
            self.stop.set()
            process = self.process
            if process is not None:
                process.terminate()
            self.worker.join(timeout=4)
            return super().destroy_node()

    class AudioAlignment(Node):
        def __init__(self):
            super().__init__("guardian_sensor_timing")
            self.camera, self.latest, self.last_audio = deque(maxlen=60), {}, 0.
            self.lock = threading.Lock()
            self.publisher = self.create_publisher(String, "/guardian/sensor_timing", 5)
            self.create_subscription(CompressedImage, "/guardian/camera/compressed",
                                     self.image, qos_profile_sensor_data)
            self.create_subscription(String, "/guardian/audio/level", self.audio, 5)

        def image(self, msg):
            stamp = msg.header.stamp.sec*1_000_000_000 + msg.header.stamp.nanosec
            if self.camera and stamp <= self.camera[-1]:
                self.camera.clear()
            self.camera.append(stamp)

        def audio(self, msg):
            value = json.loads(msg.data)
            alignment = nearest_camera(self.camera, value["block_end_receive_ns"])
            payload = dict(schema_version=1, audio_sequence=value["sequence"],
                           audio_block_end_receive_ns=value["block_end_receive_ns"],
                           rms=value["rms"], dbfs=value["dbfs"], active=value["active"],
                           recording=False, timestamp_scope="application_receipt", **alignment)
            with self.lock:
                self.latest, self.last_audio = payload, time.monotonic()
            self.publisher.publish(String(data=json.dumps(payload)))

        def status(self):
            with self.lock:
                return dict(**self.latest, audio_fresh=bool(self.last_audio and
                            time.monotonic()-self.last_audio < 1))

    rclpy.init()
    node = AudioCapture() if args.role == "capture" else AudioAlignment()
    server, server_thread = None, None
    if args.role == "align":
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/":
                    content, content_type = PAGE, "text/html; charset=utf-8"
                elif self.path == "/status.json":
                    content, content_type = json.dumps(node.status()).encode(), "application/json"
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(content)
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer((args.bind, args.port), Handler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=2)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
