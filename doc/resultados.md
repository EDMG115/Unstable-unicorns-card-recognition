# Resultados

[← Volver al README](../README.md)

## Parámetros de entrenamiento

Los principales valores de [`args.yaml`](../my_model/train/args.yaml), que contiene la configuración completa:

| Parámetro | Valor |
|---|---|
| Modelo base | `yolo11s.pt`, preentrenado |
| Épocas | 60 |
| Tamaño de lote | 16 |
| Tamaño de imagen | 640 px |
| Optimizador | `auto` |
| Semilla | 0 |
| Aumento de datos | Mosaico (desactivado en las últimas 10 épocas), volteo horizontal, escala, traslación y color |

El entrenamiento en Google Colab duró unos 154 segundos.

## Métricas

| Época | Precisión | Recall | mAP50 | mAP50-95 |
|---:|---:|---:|---:|---:|
| 1 | 0.181 | 0.111 | 0.032 | 0.024 |
| 10 | 0.002 | 0.139 | 0.001 | 0.000 |
| 20 | 0.697 | 0.768 | 0.777 | 0.647 |
| 30 | 0.945 | 0.837 | 0.950 | 0.914 |
| 40 | 0.922 | 0.920 | 0.988 | 0.952 |
| 50 | 0.968 | 0.994 | 1.000 | 0.965 |
| **59 (mejor)** | **0.977** | **0.999** | **1.000** | **0.981** |
| 60 | 0.975 | 0.999 | 1.000 | 0.978 |

- **Precisión:** qué proporción de las detecciones es correcta.
- **Recall:** qué proporción de las cartas reales se detecta.
- **mAP50 y mAP50-95:** calidad global de la detección. La segunda exige rectángulos más ajustados.

`my_model.pt` es idéntico a `train/weights/best.pt`. Los datos de todas las épocas están en [`results.csv`](../my_model/train/results.csv).

![Evolución de pérdidas y métricas](../my_model/train/results.png)

## Matriz de confusión

![Matriz de confusión](../my_model/train/confusion_matrix.png)

Las 25 cartas de validación se clasificaron correctamente. La columna *background* reúne detecciones que no corresponden a ninguna carta etiquetada. Son muchas más que las visibles en las predicciones de ejemplo, así que probablemente incluye detecciones de confianza muy baja, que `yolo_detect.py` no muestra.

## Limitaciones

- **Validación muy pequeña.** Con 10 imágenes y 25 cartas, las métricas son poco fiables como estimación del rendimiento real.
- **La clase Mejora no se evaluó.** No aparece en ninguna imagen de validación, por lo que las métricas no dicen nada sobre ella.
- **Fotos parecidas entre sí.** Hay tomas casi iguales de la misma escena (por ejemplo, la 75 y la 76). Si quedan repartidas entre entrenamiento y validación, las métricas salen infladas.
- **`--thresh` no tiene efecto.** `yolo_detect.py` recibe la opción, pero usa siempre un umbral fijo de 0.5.
- **Acentos en pantalla.** Las fuentes de OpenCV que usa `yolo_detect.py` no incluyen letras acentuadas, así que nombres como «Unicornio mágico» pueden verse con símbolos extraños.

## Mejoras sugeridas

1. Reunir más fotos, sobre todo de Instantáneo, Unicornio bebé y Mejora.
2. Dividir los datos de modo que todas las clases aparezcan en validación y las tomas de una misma escena queden en el mismo grupo.
3. Reservar un conjunto de prueba con fondos e iluminación que el modelo no haya visto.
