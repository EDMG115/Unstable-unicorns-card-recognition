# Unstable Unicorns Card Recognition Using Computer Vision

Detector de cartas del juego de mesa **Unstable Unicorns**. A partir de una foto, un video o una cámara en vivo, localiza cada carta y la clasifica en uno de siete tipos. Usa un modelo **YOLO11s** entrenado con 100 fotografías etiquetadas a mano.

![Predicciones del modelo sobre las imágenes de validación](my_model/train/val_batch0_pred.jpg)

## Documentación

| Documento | Contenido |
|---|---|
| [Datos](doc/datos.md) | Clases, número de ejemplos, formato de las etiquetas |
| [Guía paso a paso](doc/guia.md) | Instalación, etiquetado, conversión, entrenamiento y uso |
| [Resultados](doc/resultados.md) | Parámetros de entrenamiento, métricas y limitaciones |

## Resumen

| | |
|---|---|
| Tarea | Detección de objetos |
| Modelo | YOLO11s (Ultralytics), 60 épocas a 640 px |
| Dataset | 100 imágenes, 281 cartas etiquetadas |
| Clases | Instantáneo, Mejora, Desventaja, Magia, Unicornio mágico, Unicornio básico, Unicornio bebé |
| mAP50 / mAP50-95 | 1.000 / 0.981 |

> Las métricas provienen de solo 10 imágenes de validación, sin ningún ejemplo de la clase Mejora. Consulta las [limitaciones](doc/resultados.md#limitaciones) antes de interpretarlas.

## Uso rápido

Se recomienda Python 3.12, la versión usada en el proyecto.

```bash
git clone https://github.com/EDMG115/IA-Imagenes_Unicornios_Magicos
cd IA-Imagenes_Unicornios_Magicos
pip install -r requirements.txt
cd my_model
```

| Fuente | Comando |
|---|---|
| Carpeta de imágenes | `python yolo_detect.py --model my_model.pt --source ../data/images` |
| Una imagen | `python yolo_detect.py --model my_model.pt --source foto.jpg` |
| Video | `python yolo_detect.py --model my_model.pt --source video.mp4` |
| Cámara USB | `python yolo_detect.py --model my_model.pt --source usb0 --resolution 1280x720` |

Si tienes más de una cámara, prueba con `usb1`, `usb2`, etc.

Con la ventana de resultados activa: **Q** sale, **S** pausa y **P** guarda la imagen en `capture.png`. Con imágenes, cualquier otra tecla pasa a la siguiente.

## Estructura del repositorio

```text
├── convertir.py       Convierte el JSON de Label Studio a formato YOLO
├── etiquetado.json    Anotaciones originales exportadas de Label Studio
├── requirements.txt   Dependencias de Python
├── imagenes/          Las 100 fotografías originales
├── data/              Dataset en formato YOLO (images/, labels/, classes.txt)
├── data.zip           El mismo dataset, comprimido para subirlo a Colab
├── my_model/
│   ├── my_model.pt    Modelo entrenado
│   ├── yolo_detect.py Programa de detección
│   └── train/         Pesos, métricas y gráficas del entrenamiento
├── my_model.zip       Modelo y resultados, tal como se descargaron de Colab
└── doc/               Documentación y capturas
```

## Créditos

- Cuaderno de entrenamiento y `yolo_detect.py`: Evan Juras, [EJ Technology Consultants](https://www.ejtech.io), repositorio [Train-and-Deploy-YOLO-Models](https://github.com/EdjeElectronics/Train-and-Deploy-YOLO-Models).
- [Ultralytics](https://github.com/ultralytics/ultralytics) (YOLO11) y [Label Studio](https://labelstud.io).
- Unstable Unicorns y sus ilustraciones pertenecen a sus respectivos dueños. Este proyecto no es oficial.
