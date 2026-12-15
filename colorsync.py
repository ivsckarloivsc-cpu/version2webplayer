#!/usr/bin/env python3
"""
colorsync.py - takes a tiny screenshot (16x16) of your screen every second and
serves the colours to the Squircle Lyrics page, so its background matches what
is on screen (e.g. a YouTube video).

Setup (once):      pip install mss pillow
Run:               python colorsync.py
Only part of the screen (x,y,width,height - e.g. just the video):
                   python colorsync.py --region 100,200,960,540
Other options:     --monitor 2   --interval 0.5   --port 8765

Then on the page: Settings -> "Live colours from my screen".

Notes
- Nothing is saved or sent anywhere except to this computer (127.0.0.1).
- macOS: allow your terminal under System Settings -> Privacy & Security -> Screen Recording.
- Don't let the page itself fill the captured area, or it will follow its own colours:
  put the video in another window / monitor, or use --region on the video.
"""
import argparse, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import mss
    from PIL import Image
except ImportError:
    raise SystemExit("Please run:  pip install mss pillow")

latest = {"pixels": [0] * 768, "w": 0, "h": 0, "t": 0}

def grab_loop(a):
    region = None
    if a.region:
        x, y, w, h = [int(v) for v in a.region.split(",")]
        region = {"left": x, "top": y, "width": w, "height": h}
    with mss.mss() as sct:
        mon = region or sct.monitors[min(a.monitor, len(sct.monitors) - 1)]
        while True:
            t0 = time.time()
            try:
                shot = sct.grab(mon)
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                small = img.resize((16, 16), Image.BOX)
                latest["pixels"] = [c for px in small.getdata() for c in px]
                latest["w"], latest["h"], latest["t"] = shot.width, shot.height, time.time()
            except Exception as e:
                print("capture failed:", e)
            time.sleep(max(0.05, a.interval - (time.time() - t0)))

class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")
    def do_OPTIONS(self):
        self.send_response(204); self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*"); self.end_headers()
    def do_GET(self):
        body = json.dumps(latest).encode()
        self.send_response(200); self._cors()
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--region"); p.add_argument("--monitor", type=int, default=1)
    p.add_argument("--interval", type=float, default=1.0); p.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    threading.Thread(target=grab_loop, args=(a,), daemon=True).start()
    print(f"colorsync running on http://127.0.0.1:{a.port}/colors  (Ctrl+C to stop)")
    try: ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
    except KeyboardInterrupt: pass
