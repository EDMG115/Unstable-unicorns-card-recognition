# Datos

[← Volver al README](../README.md)

## Resumen

| | |
|---|---|
| Imágenes | 100 fotografías JPEG |
| Resolución | 1600×1200 (horizontales) y 1200×1600 (verticales) |
| Cartas etiquetadas | 281 |
| Cartas por imagen | De 1 a 9, con promedio de 2.8 |
| Imágenes sin etiquetas | 0 |
| Etiquetado | Manual, con polígonos, en Label Studio (30 de noviembre de 2026) |

## Clases

| ID | Clase | Cartas etiquetadas | Imágenes en que aparece |
|---:|---|---:|---:|
| 0 | Instantáneo | 23 | 21 |
| 1 | Mejora | 33 | 26 |
| 2 | Desventaja | 38 | 35 |
| 3 | Magia | 57 | 45 |
| 4 | Unicornio mágico | 63 | 44 |
| 5 | Unicornio básico | 36 | 30 |
| 6 | Unicornio bebé | 31 | 23 |
| | **Total** | **281** | |

Una imagen puede contener varias clases, por eso la última columna no se suma. Las clases están desbalanceadas: hay casi el triple de Unicornio mágico que de Instantáneo.

El orden de los ID importa: debe ser el mismo en `convertir.py`, `data/classes.txt` y el modelo.

## Archivos

| Ruta | Contenido |
|---|---|
| `imagenes/` | Fotografías originales |
| `etiquetado.json` | Exportación de Label Studio, con los polígonos originales |
| `data/images/` | Las mismas fotografías, con el nombre que les asignó Label Studio |
| `data/labels/` | Un `.txt` por imagen, en formato YOLO |
| `data/classes.txt` | Nombres de las clases, en orden de ID |
| `data.zip` | Copia comprimida de `data/`, usada para entrenar en Colab |

## Formato de las etiquetas

Cada línea de un `.txt` describe una carta:

```text
<id_clase> <x_centro> <y_centro> <ancho> <alto>
```

Las coordenadas están normalizadas entre 0 y 1 respecto al tamaño de la imagen.

Las cartas se marcaron con polígonos, pero el modelo se entrenó para detección, que usa rectángulos. `convertir.py` calcula el rectángulo horizontal que encierra cada polígono. En cartas inclinadas, ese rectángulo incluye parte del fondo.

## División para el entrenamiento

El cuaderno de Colab separa el dataset en 90 % para entrenamiento y 10 % para validación. Las 10 imágenes de validación fueron las números 4, 5, 27, 47, 57, 61, 75, 76, 83 y 89, y contienen:

| Clase | Cartas en validación |
|---|---:|
| Instantáneo | 4 |
| Mejora | **0** |
| Desventaja | 3 |
| Magia | 5 |
| Unicornio mágico | 6 |
| Unicornio básico | 2 |
| Unicornio bebé | 5 |
| **Total** | **25** |
