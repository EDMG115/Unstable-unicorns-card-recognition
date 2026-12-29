"""Convierte el JSON exportado de Label Studio a un dataset en formato YOLO.

Lee JSON_FILE, copia las imágenes anotadas desde MEDIA_DIR y genera en OUT_DIR
las carpetas images/ y labels/, el archivo classes.txt y, al final, data.zip.

Uso (desde la raíz del repositorio): python convertir.py
"""

import json
import os
import shutil

# ---- CONFIGURACIÓN ----
JSON_FILE = "etiquetado.json"
MEDIA_DIR = r"C:\Users\edwin\AppData\Local\label-studio\label-studio\media"
CLASSES = [
    "Instantáneo",
    "Mejora",
    "Desventaja",
    "Magia",
    "Unicornio mágico",
    "Unicornio básico",
    "Unicornio bebé",
]
MODO = "deteccion"  # "deteccion" o "segmentacion"
OUT_DIR = "data"
# -----------------------

os.makedirs(os.path.join(OUT_DIR, "images"), exist_ok=True)
os.makedirs(os.path.join(OUT_DIR, "labels"), exist_ok=True)

with open(JSON_FILE, encoding="utf-8") as f:
    tasks = json.load(f)


def clamp(v):
    """Limita v al rango [0, 1]."""
    return max(0.0, min(1.0, v))


ok, sin_anot, no_encontradas = 0, 0, 0

for task in tasks:
    anots = [a for a in task.get("annotations", []) if not a.get("was_cancelled")]
    if not anots:
        sin_anot += 1
        continue

    img_path = task["data"]["image"]
    rel = img_path.replace("/data/", "", 1).replace("/", os.sep)
    origen = os.path.join(MEDIA_DIR, rel)
    nombre = os.path.basename(origen)

    if not os.path.exists(origen):
        print("No encontrada:", origen)
        no_encontradas += 1
        continue

    lineas = []
    for r in anots[0]["result"]:
        v = r["value"]
        tipo = r.get("type")

        if tipo == "polygonlabels":
            etiqueta = v["polygonlabels"][0]
            pts = [(clamp(px / 100), clamp(py / 100)) for px, py in v["points"]]
        elif tipo == "rectanglelabels":
            etiqueta = v["rectanglelabels"][0]
            x0, y0 = v["x"] / 100, v["y"] / 100
            x1, y1 = x0 + v["width"] / 100, y0 + v["height"] / 100
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        else:
            continue

        if etiqueta not in CLASSES:
            print("Clase desconocida:", etiqueta)
            continue
        cid = CLASSES.index(etiqueta)

        if MODO == "segmentacion":
            coords = " ".join(f"{x:.6f} {y:.6f}" for x, y in pts)
            lineas.append(f"{cid} {coords}")
        else:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
            w, h = xmax - xmin, ymax - ymin
            lineas.append(
                f"{cid} {(xmin + xmax) / 2:.6f} {(ymin + ymax) / 2:.6f} {w:.6f} {h:.6f}"
            )

    shutil.copy(origen, os.path.join(OUT_DIR, "images", nombre))
    txt = os.path.splitext(nombre)[0] + ".txt"
    with open(os.path.join(OUT_DIR, "labels", txt), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))
    ok += 1

with open(os.path.join(OUT_DIR, "classes.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(CLASSES))

shutil.make_archive("data", "zip", OUT_DIR)

print(f"Listo ({MODO}): {ok} imágenes convertidas")
print(f"Sin anotaciones: {sin_anot} | No encontradas: {no_encontradas}")
print("Se creó data.zip")
