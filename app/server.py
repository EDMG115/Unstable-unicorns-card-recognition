"""Servidor de la app web. Uso: python app/server.py y abrir http://localhost:8000"""

import asyncio
import base64
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import cv2
import numpy as np
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from game import Game  # noqa: E402
from vision import HUES, Detector, rectify  # noqa: E402

CONFIG = HERE / "config.json"
MOTION = 0.02  # fracción del tablero que cambia cuando hay una mano


class Session:
    """Una sola mesa: se conserva aunque se recargue la página."""

    def __init__(self):
        self.detector = Detector()
        self.game = Game()
        self.corners = [[0.1, 0.03], [0.9, 0.03], [0.9, 0.97], [0.1, 0.97]]
        self.prev = None
        if CONFIG.exists():
            self.configure(json.loads(CONFIG.read_text(encoding="utf-8")))

    def config(self):
        g = self.game
        return {
            "board_cm": list(g.board_cm),
            "corners": self.corners,
            "dividers": list(g.dividers),
            "goal": g.goal,
            "hues": self.detector.measured,
        }

    def configure(self, c):
        g = self.game
        if "board_cm" in c:
            w, h = (float(v) for v in c["board_cm"])
            if not (15 <= w <= 200 and 15 <= h <= 200):
                raise ValueError("El tablero debe medir entre 15 y 200 cm por lado")
            g.board_cm = (w, h)
        if "corners" in c:
            pts = np.float32(c["corners"])
            if pts.shape != (4, 2) or not cv2.isContourConvex(pts):
                raise ValueError("Las 4 esquinas deben formar un cuadrilátero sin cruces")
            self.corners = pts.tolist()
        if "dividers" in c:
            g.dividers = tuple(sorted(float(v) for v in c["dividers"]))
        if "goal" in c:
            g.goal = max(1, int(c["goal"]))
        if "hues" in c:
            self.detector.calibrate({k: float(v) for k, v in c["hues"].items() if k in HUES})

    def save(self):
        CONFIG.write_text(json.dumps(self.config(), ensure_ascii=False, indent=2), encoding="utf-8")

    def command(self, msg):
        if "config" in msg:
            self.configure(msg["config"])
        elif "correct" in msg:
            kind = msg["correct"]["type"]
            if kind not in HUES:
                raise ValueError("Tipo desconocido")
            hue = self.game.correct(msg["correct"]["id"], kind)
            if hue is not None:
                self.detector.calibrate({**self.detector.measured, kind: hue})
        elif msg.get("reset_colors"):
            self.detector.calibrate({})
        elif msg.get("reset"):
            self.game.reset()
        self.save()
        return {"config": self.config(), **self.game.state()}

    def frame(self, data):
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Imagen no válida")
        t0 = time.perf_counter()
        board = rectify(img, self.corners, self.game.board_cm)
        small = cv2.GaussianBlur(cv2.resize(cv2.cvtColor(board, cv2.COLOR_BGR2GRAY), (160, 107)), (5, 5), 0)
        busy = self.prev is not None and float((cv2.absdiff(small, self.prev) > 25).mean()) > MOTION
        self.prev = small
        self.game.update(self.detector(board), time.time(), busy)
        jpg = cv2.imencode(".jpg", board, [cv2.IMWRITE_JPEG_QUALITY, 80])[1]
        return {
            "board": base64.b64encode(jpg).decode(),
            "busy": busy,
            "ms": round((time.perf_counter() - t0) * 1000),
            **self.game.state(),
        }


app = FastAPI()
session = Session()
lock = asyncio.Lock()


@app.websocket("/ws")
async def ws(sock: WebSocket):
    # Solo la propia página puede conectarse, no otras webs abiertas en el navegador.
    if urlsplit(sock.headers.get("origin", "")).netloc != sock.headers.get("host"):
        await sock.close(code=1008)
        return
    await sock.accept()
    await sock.send_json({"config": session.config(), **session.game.state()})
    try:
        while True:
            m = await sock.receive()
            if m["type"] == "websocket.disconnect":
                return
            is_frame = m.get("bytes") is not None
            async with lock:
                try:
                    if is_frame:
                        out = await asyncio.to_thread(session.frame, m["bytes"])
                    else:
                        out = session.command(json.loads(m["text"]))
                except (ValueError, KeyError, TypeError) as e:
                    out = {"error": str(e)}
            await sock.send_json({"frame": is_frame, **out})
    except WebSocketDisconnect:
        pass


app.mount("/", StaticFiles(directory=HERE / "static", html=True))

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
