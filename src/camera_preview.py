#!/usr/bin/env python3
"""Temporary LAN-only UVC preview; no recording and no cloud services."""

import argparse
from collections import deque
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2


PAGE = """<!doctype html><html lang="th"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RDK X5 — Live Camera</title>
<style>body{background:#111827;color:#f9fafb;font:18px sans-serif;margin:24px}
main{max-width:1000px;margin:auto}img{width:100%;background:#000;border-radius:12px}
p{line-height:1.6}a{color:#93c5fd}</style><main>
<h1>RDK X5 · ภาพสดจากกล้อง</h1>
<p>หันกล้องแล้วดูภาพด้านล่างได้เลย ภาพหน้านี้ยังไม่มีกรอบ AI และไม่ได้บันทึกวิดีโอ</p>
<img src="/stream.mjpg" alt="ภาพสดจากกล้อง RDK X5">
<p>วางขวดน้ำหรือโทรศัพท์ให้เห็นเต็มชิ้น และหลีกเลี่ยงแสงย้อน</p>
<p><a href="/">โหลดภาพใหม่</a></p></main></html>""".encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="/dev/video0")
    parser.add_argument("--bind", required=True, help="Board LAN address")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--exposure-ms", type=float, default=None,
                        help="Optional fixed exposure in milliseconds; otherwise preserve camera settings")
    args = parser.parse_args()
    if args.fps <= 0:
        parser.error("FPS must be positive")
    if args.exposure_ms is not None and not .3 <= args.exposure_ms <= 204.7:
        parser.error("Exposure must be .3..204.7 ms for the verified webcam")

    def open_camera():
        camera = cv2.VideoCapture(args.device, cv2.CAP_V4L2)
        camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera.set(cv2.CAP_PROP_FPS, args.fps)
        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if camera.isOpened():
            if args.exposure_ms is not None:
                try:
                    exposure = round(args.exposure_ms * 10)
                    subprocess.run(["v4l2-ctl", "-d", args.device,
                                    f"--set-ctrl=auto_exposure=1,exposure_time_absolute={exposure}"],
                                   check=True, timeout=3, capture_output=True)
                except Exception:
                    camera.release()
                    raise
            return camera
        camera.release()
        return None

    state = {"jpeg": None, "sequence": 0, "running": True, "last_frame": 0.0,
             "fps": 0., "error": "Starting camera", "reopens": 0}
    condition = threading.Condition()

    def capture():
        camera, failures = None, 0
        timings = deque(maxlen=120)
        try:
            while state["running"]:
                if camera is None:
                    try:
                        camera = open_camera()
                    except Exception as exc:
                        with condition:
                            state["error"] = f"Camera configuration failed: {exc}"
                        time.sleep(1)
                        continue
                    if camera is None:
                        with condition:
                            state["error"] = "Camera unavailable; retrying"
                        time.sleep(1)
                        continue
                    with condition:
                        state["reopens"] += 1
                ok, frame = camera.read()
                if not ok:
                    failures += 1
                    with condition:
                        state["error"] = "Camera read failed"
                    if failures >= 5:
                        camera.release()
                        camera, failures = None, 0
                        timings.clear()
                    time.sleep(0.1)
                    continue
                failures = 0
                ok, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
                if ok:
                    now = time.monotonic()
                    timings.append(now)
                    fps = (len(timings)-1)/(timings[-1]-timings[0]) if len(timings)>1 else 0.
                    with condition:
                        state.update(jpeg=jpeg.tobytes(), sequence=state["sequence"] + 1,
                                     last_frame=now, fps=fps, error="")
                        condition.notify_all()
        finally:
            if camera is not None:
                camera.release()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(PAGE)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(PAGE)
            elif self.path == "/status.json":
                with condition:
                    data = {key: state[key] for key in ("sequence", "fps", "error", "reopens")}
                    data["age_seconds"] = time.monotonic()-state["last_frame"] if state["last_frame"] else None
                    data["requested_fps"] = args.fps
                    data["configured_exposure_ms"] = args.exposure_ms
                    data["pid"] = os.getpid()
                encoded = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(encoded)
            elif self.path == "/stream.mjpg":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                sequence = -1
                try:
                    while state["running"]:
                        with condition:
                            ready = condition.wait_for(
                                lambda: state["sequence"] != sequence and state["jpeg"] is not None,
                                timeout=5,
                            )
                            if not ready or time.monotonic() - state["last_frame"] > 5:
                                break
                            jpeg, sequence = state["jpeg"], state["sequence"]
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                         + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

    worker = threading.Thread(target=capture, daemon=True)
    server = ThreadingHTTPServer((args.bind, args.port), Handler)
    server.daemon_threads = True
    worker.start()
    print(f"Preview: http://{args.bind}:{args.port}/ | PID {os.getpid()} | requested FPS {args.fps}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        state["running"] = False
        server.server_close()
        worker.join(timeout=2)


if __name__ == "__main__":
    main()
