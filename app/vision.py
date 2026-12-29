"""Detección de cartas sobre un tablero visto desde arriba.

1. Se corrige la perspectiva del tablero (la imagen queda a escala real).
2. YOLO localiza las cartas.
3. El color de las esquinas de cada carta decide su tipo. Si no hay color
   claro, se usa la clase de YOLO.
"""

from pathlib import Path

import cv2
import numpy as np

PX_CM = 20  # resolución del tablero rectificado
CARD_CM = (6.3, 8.8)
CW, CH = int(CARD_CM[0] * PX_CM), int(CARD_CM[1] * PX_CM)

# Tono (grados en el plano a-b de CIELAB, relativo al blanco de la carta) de la
# esquina de cada tipo. Medido sobre las cartas etiquetadas de este proyecto.
HUES = {
    "Instantáneo": 36,
    "Mejora": 65,
    "Desventaja": 92,
    "Magia": 121,
    "Unicornio mágico": 258,
    "Unicornio básico": 302,
    "Unicornio bebé": 336,
}
MIN_CHROMA = 12

MODEL = Path(__file__).resolve().parent.parent / "my_model" / "my_model.pt"


def rectify(frame, corners, board_cm):
    """Endereza el tablero. corners: 4 puntos 0-1 (sup-izq, sup-der, inf-der, inf-izq)."""
    h, w = frame.shape[:2]
    bw, bh = (int(round(c * PX_CM)) for c in board_cm)
    src = np.float32(corners) * [w, h]
    dst = np.float32([[0, 0], [bw, 0], [bw, bh], [0, bh]])
    m = cv2.getPerspectiveTransform(np.float32(src), dst)
    return cv2.warpPerspective(frame, m, (bw, bh), flags=cv2.INTER_LINEAR)


def warp_card(img, quad):
    """Recorta una carta en vertical (CW x CH) a partir de sus 4 esquinas."""
    q = np.float32(quad)
    if np.linalg.norm(q[0] - q[1]) > np.linalg.norm(q[1] - q[2]):
        q = np.roll(q, -1, axis=0)
    dst = np.float32([[0, 0], [CW, 0], [CW, CH], [0, CH]])
    return cv2.warpPerspective(img, cv2.getPerspectiveTransform(q, dst), (CW, CH))


_y, _x = np.mgrid[:CH, :CW]
_CORNERS = [
    (a + b < 26) & (a + b > 8) & (a > 2) & (b > 2)
    for a, b in (
        (_x, _y),
        (CW - 1 - _x, _y),
        (CW - 1 - _x, CH - 1 - _y),
        (_x, CH - 1 - _y),
    )
]


def corner_hue(card):
    """Tono de las dos esquinas opuestas de color, o None si no hay color claro."""
    lab = cv2.cvtColor(card, cv2.COLOR_BGR2LAB).astype(np.float32)
    light = lab[..., 0]
    white = lab[light >= np.percentile(light, 85)].mean(axis=0)[1:]
    ab = np.array([np.median(lab[m], axis=0)[1:] for m in _CORNERS]) - white
    chroma = np.hypot(ab[:, 0], ab[:, 1])
    pair = max(((0, 2), (1, 3)), key=lambda p: min(chroma[p[0]], chroma[p[1]]))
    a, b = ab[list(pair)].mean(axis=0)
    strength = float(min(chroma[pair[0]], chroma[pair[1]]))
    if strength < MIN_CHROMA:
        return None
    return float(np.degrees(np.arctan2(b, a)) % 360)


def _gap(a, b):
    return abs((a - b + 180) % 360 - 180)


def camera_hues(measured):
    """Tonos de referencia ajustados a una cámara.

    measured: tonos medidos en ella, por tipo. Una dominante de color desplaza de
    forma parecida los tonos vecinos, así que los tipos sin medir heredan el
    desplazamiento del tipo medido más cercano (a menos de 40 grados).
    """
    out = {}
    for kind, hue in HUES.items():
        near = min(measured, key=lambda k: _gap(HUES[k], hue), default=None)
        if near and _gap(HUES[near], hue) < 40:
            hue += (measured[near] - HUES[near] + 180) % 360 - 180
        out[kind] = hue % 360
    return out


def hue_type(hue, hues=HUES):
    """Tipo cuyo tono de referencia es el más cercano."""
    return min(hues, key=lambda k: _gap(hue, hues[k]))


def find_quad(img, box):
    """Ajusta un rectángulo girado a la carta que hay dentro de box."""
    x0, y0, x1, y1 = box
    pad = 8
    px, py = max(0, int(x0) - pad), max(0, int(y0) - pad)
    crop = img[py : int(y1) + pad, px : int(x1) + pad]
    fallback = np.float32([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return fallback
    rect = cv2.minAreaRect(max(contours, key=cv2.contourArea))
    short, long = sorted(rect[1])
    if not (0.85 < short / CW < 1.15 and 0.85 < long / CH < 1.15):
        return fallback
    return np.float32(cv2.boxPoints(rect)) + [px, py]


class Detector:
    def __init__(self, model=MODEL, conf=0.1, imgsz=640):
        from ultralytics import YOLO

        self.model = YOLO(str(model), task="detect")
        self.conf, self.imgsz = conf, imgsz
        self.calibrate({})

    def calibrate(self, measured):
        self.measured = dict(measured)
        self.hues = camera_hues(self.measured)

    def __call__(self, board):
        res = self.model(
            board, conf=self.conf, imgsz=self.imgsz, agnostic_nms=True, iou=0.5, verbose=False
        )[0]
        cards = []
        for b in res.boxes:
            box = b.xyxy[0].tolist()
            w, h = box[2] - box[0], box[3] - box[1]
            # Una carta entera, girada como sea, mide entre 6.3 y 10.8 cm por lado.
            if min(w, h) < 0.8 * CW or max(w, h) > 1.3 * CH:
                continue
            quad = find_quad(board, box)
            hue = corner_hue(warp_card(board, quad))
            conf = float(b.conf)
            if hue is None and conf < 0.85:
                continue  # ni esquinas de color ni confianza: no es una carta
            cards.append(
                {
                    "type": self.model.names[int(b.cls)] if hue is None else hue_type(hue, self.hues),
                    "hue": None if hue is None else round(hue, 1),
                    "conf": round(conf, 2),
                    "x": float(quad[:, 0].mean()) / board.shape[1],
                    "y": float(quad[:, 1].mean()) / board.shape[0],
                    "quad": (quad / [board.shape[1], board.shape[0]]).round(4).tolist(),
                }
            )
        return cards
