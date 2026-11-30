#!/usr/bin/env python3
"""Live BPU detection consuming the existing raw preview; no video recording."""
import argparse
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
import urllib.request

import cv2
import numpy as np
from bpu_detector import BpuDetector
from tracking_rules import GuardianRules


PAGE = """<!doctype html><html lang="th"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RDK X5 · Live AI</title><style>
body{background:#111827;color:#f9fafb;font:18px sans-serif;margin:20px}
main{max-width:1000px;margin:auto}img{width:100%;border-radius:12px}
p{line-height:1.6}#metrics{background:#1f2937;padding:14px;border-radius:8px}
a{color:#93c5fd}</style><main><h1>RDK X5 · ภาพสด AI</h1>
<p>YOLOv5 บน BPU + ติดตามบน CPU · แสดงเฉพาะโทรศัพท์ตามคลาสที่กำหนด</p>
<div id="metrics">กำลังเริ่มระบบ…</div><p><img id="live" src="/stream.mjpg"
alt="ภาพสดพร้อมกรอบตรวจจับ AI"></p>
<p>กรอบกลางภาพคือพื้นที่ทดสอบ วางโทรศัพท์ในกรอบเกิน 2 วินาทีจะขึ้น ALERT
ลองเอาออกแล้ววางกลับ เลข # คือหมายเลขติดตามชั่วคราว ไม่ได้บันทึกวิดีโอ</p>
<p>HOLD = จำการแจ้งครั้งเดิมไว้เมื่อภาพตรวจจับหลุด ต้องไม่พบโทรศัพท์ในพื้นที่
ต่อเนื่อง 2 วินาทีก่อนเริ่มรอบแจ้งเตือนใหม่</p>
<p><a href="/">โหลดใหม่</a> · <a href="http://127.0.0.1:8080/">ภาพสดปกติ</a></p>
<p>ต้นแบบนี้ยังไม่ได้เชื่อม ROS 2 ตัวเลข Processing นับตั้งแต่รับเฟรมจากสตรีม
จนประมวลผลเสร็จ ไม่ใช่ความหน่วงจากเซนเซอร์ถึงหน้าจอ</p></main>
<script>let previousStatus=null;async function poll(){try{const s=await(await fetch('/status.json',
{cache:'no-store'})).json();document.getElementById('metrics').textContent=
s.status+' | '+s.fps.toFixed(1)+' FPS | BPU '+s.inference_ms.toFixed(1)+
' ms | Processing '+s.processing_ms.toFixed(1)+' ms | Frames '+s.frames+
' | Zone '+s.zone_state+' | Alerts '+s.alert_count+' | Tracks '+s.track_ids.join(', ');
document.getElementById('metrics').style.border='2px solid '+
(s.status==='STALE'?'#9ca3af':s.zone_state==='ALERT'?'#ef4444':'#eab308');
if(s.status==='LIVE' && previousStatus && previousStatus!=='LIVE'){
document.getElementById('live').src='/stream.mjpg?t='+Date.now();}
previousStatus=s.status;
}catch(e){document.getElementById('metrics').textContent=
'กำลังเชื่อมต่อใหม่…';}setTimeout(poll,1000)}poll();
document.getElementById('live').onerror=function(){setTimeout(()=>{this.src=
'/stream.mjpg?t='+Date.now()},2000)};</script></html>""".encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="http://127.0.0.1:8080/stream.mjpg")
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--model", default="/app/pydev_demo/models/yolov5s_672x672_nv12.bin")
    parser.add_argument("--classes", default="cell phone", help="Comma-separated target classes")
    parser.add_argument("--dwell", type=float, default=2.)
    args = parser.parse_args()
    detector = BpuDetector(args.model)
    rules = GuardianRules(dwell=args.dwell, classes=args.classes.split(","))
    condition = threading.Condition()
    running = threading.Event()
    running.set()
    state = dict(source=None, source_seq=0, received=0., jpeg=None, frames=0,
                 completed=0., fps=0., inference_ms=0., processing_ms=0.,
                 classes=[], track_ids=[], alert_count=0, last_alert=None, zone_state="CLEAR",
                 error="Waiting for camera")
    timings = deque(maxlen=120)

    def receive():
        while running.is_set():
            try:
                with urllib.request.urlopen(args.source, timeout=5) as response:
                    buffer = bytearray()
                    while running.is_set():
                        chunk = response.read1(65536)
                        if not chunk:
                            raise RuntimeError("Camera stream closed")
                        buffer.extend(chunk)
                        while True:
                            start = buffer.find(b"\xff\xd8")
                            end = buffer.find(b"\xff\xd9", max(start, 0))
                            if start < 0 or end < 0:
                                break
                            received = time.monotonic()
                            jpeg = bytes(buffer[start:end + 2])
                            del buffer[:end + 2]
                            with condition:
                                state.update(source=jpeg, received=received,
                                             source_seq=state["source_seq"] + 1)
                                condition.notify_all()
                        if len(buffer) > 2 * 1024 * 1024:
                            raise RuntimeError("Invalid or oversized camera stream frame")
            except Exception as exc:
                with condition:
                    state["error"] = str(exc)
                time.sleep(1)

    def detect():
        sequence = 0
        last_report = 0.
        while running.is_set():
            with condition:
                ready = condition.wait_for(
                    lambda: state["source_seq"] != sequence or not running.is_set(), timeout=2)
                if not ready or not running.is_set():
                    continue
                jpeg, received, sequence = state["source"], state["received"], state["source_seq"]
            try:
                frame = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
                if frame is None:
                    raise RuntimeError("Cannot decode camera JPEG")
                detections, inference_ms = detector.detect(frame)
                tracks, events, zone_state = rules.update(detections, received,
                                                          frame.shape[1], frame.shape[0])
                zone_color = (0, 0, 255) if zone_state == "ALERT" else (0, 255, 255)
                height, width = frame.shape[:2]
                left, top, right, bottom = rules.zone
                cv2.rectangle(frame, (int(left * width), int(top * height)),
                              (int(right * width), int(bottom * height)), zone_color, 2)
                cv2.putText(frame, f'Zone {zone_state} | Alerts {rules.alert_count}', (10, height - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, .6, zone_color, 2)
                for event in events:
                    print("ALERT " + json.dumps(event), flush=True)
                for item in tracks:
                    x1, y1, x2, y2 = map(int, item["bbox"])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    label = f'#{item["id"]} {item["name"]} {item["score"]:.2f} {item["dwell_seconds"]:.1f}s'
                    cv2.putText(frame, label, (max(0, x1), max(16, y1 - 6)),
                                cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 255, 0), 2)
                cv2.putText(frame, f'RDK X5 BPU | {inference_ms:.1f} ms', (10, 22),
                            cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 255, 255), 2)
                ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if not ok:
                    raise RuntimeError("Cannot encode annotated frame")
                completed = time.monotonic()
                timings.append(completed)
                fps = (len(timings) - 1) / (timings[-1] - timings[0]) if len(timings) > 1 else 0.
                with condition:
                    state.update(jpeg=encoded.tobytes(), frames=state["frames"] + 1,
                                 completed=completed, fps=fps, inference_ms=inference_ms,
                                 processing_ms=(completed - received) * 1000,
                                 classes=sorted({d["name"] for d in tracks}),
                                 track_ids=[t["id"] for t in tracks if t["confirmed"]],
                                 zone_state=zone_state, alert_count=rules.alert_count,
                                 last_alert=rules.last_alert, error="")
                    condition.notify_all()
                if completed - last_report >= 5:
                    print(json.dumps(status()), flush=True)
                    last_report = completed
            except Exception as exc:
                with condition:
                    state["error"] = str(exc)
                print(f"Detection error: {exc}", flush=True)
                time.sleep(.5)

    def status():
        with condition:
            age = time.monotonic() - state["completed"] if state["completed"] else None
            return dict(status="LIVE" if age is not None and age < 3 and not state["error"]
                        else "STALE", frames=state["frames"], fps=state["fps"],
                        inference_ms=state["inference_ms"], processing_ms=state["processing_ms"],
                        classes=state["classes"], frame_age_seconds=age, error=state["error"],
                        zone_state=state["zone_state"] if age is not None and age < 3 and not state["error"] else "STALE",
                        track_ids=state["track_ids"], alert_count=state["alert_count"],
                        last_alert=state["last_alert"])

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_bytes(self, data, mime, code=200):
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/":
                self.send_bytes(PAGE, "text/html; charset=utf-8")
            elif path == "/status.json":
                self.send_bytes(json.dumps(status()).encode(), "application/json")
            elif path == "/snapshot.jpg":
                with condition:
                    jpeg, completed = state["jpeg"], state["completed"]
                if jpeg and time.monotonic() - completed < 3:
                    self.send_bytes(jpeg, "image/jpeg")
                else:
                    self.send_error(503, "No fresh AI frame")
            elif path == "/stream.mjpg":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                sequence = -1
                try:
                    while running.is_set():
                        with condition:
                            ready = condition.wait_for(lambda: state["jpeg"] is not None and
                                                       state["frames"] != sequence, timeout=5)
                            if not ready or time.monotonic() - state["completed"] > 3:
                                break
                            jpeg, sequence = state["jpeg"], state["frames"]
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                         + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

    server = ThreadingHTTPServer((args.bind, args.port), Handler)
    server.daemon_threads = True
    for worker in (receive, detect):
        threading.Thread(target=worker, daemon=True).start()
    print(f"Live BPU preview: http://{args.bind}:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        running.clear()
        with condition:
            condition.notify_all()
        server.server_close()


if __name__ == "__main__":
    main()
