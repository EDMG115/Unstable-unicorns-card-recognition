# App web en tiempo real

[← Volver al README](../README.md)

Una cámara fija sobre la mesa sigue una partida de dos jugadores: cuenta los unicornios de cada uno, muestra la última carta del descarte y registra los movimientos.

## Ejemplo de una partida

La mesa vista por la cámara, con 5 cartas del Jugador A a la izquierda, el descarte y el mazo en el centro, y 2 cartas del Jugador B a la derecha:

![Mesa durante la partida](img/partida_mesa.jpg)

La misma mesa en la app, tras corregir el tipo de una carta:

![La app con las 8 cartas reconocidas](img/partida_app.png)

## Instalación y uso

Con el entorno de Python activo, desde la raíz del repositorio:

```bash
pip install -r requirements-app.txt
python app/server.py
```

Abre <http://localhost:8000>. El navegador solo permite usar la cámara desde `localhost` o con HTTPS.

1. Cierra cualquier otra aplicación que use la cámara y pulsa **Iniciar cámara**.
2. En **Ajustes**, arrastra los cuatro puntos a las esquinas del tablero.
3. Si el texto de las cartas se ve al revés, marca **La imagen está en espejo**.
4. Si el Jugador A queda a la derecha, pulsa **Girar tablero 180°**.
5. Si una carta tiene el tipo equivocado, haz clic en ella y elige el correcto. La app ajusta los colores a tu cámara y tu luz.

Si la cámara no abre, puede estar ocupada por otra pestaña o aplicación: ciérrala, o elige otra cámara en **Ajustes**. Si sigue sin responder, desconéctala y vuelve a conectarla.

Los ajustes del tablero y los colores se guardan en `app/config.json`. La partida se conserva al recargar la página, pero no al cerrar el servidor.

## Disposición de la mesa

Medidas de referencia: tablero de 49.5 × 33 cm con la cámara a 66 cm de altura.

```text
┌──────────┬──────────┬────────────┬──────────┬──────────┐
│ A fila 1 │ A fila 2 │ Descarte   │ B fila 2 │ B fila 1 │
│          │          │ y mazo     │          │          │
└──────────┴──────────┴────────────┴──────────┴──────────┘
```

Cada jugador tiene dos filas como máximo. La fila 1 es la más cercana a él.

## Cómo funciona

1. **Perspectiva:** las cuatro esquinas se usan para enderezar el tablero y dejarlo a escala real.
2. **Localización:** el modelo YOLO encuentra las cartas y se descarta lo que no tiene su tamaño.
3. **Tipo:** lo decide el color de las esquinas de la carta. Si no hay un color claro, se usa la clase de YOLO.
4. **Seguimiento:** una carta cuenta tras verse 1 segundo y se retira tras 4 segundos sin verse. Mientras hay movimiento, como una mano sobre la mesa, no se retira ninguna.

## Pruebas realizadas

- **Color de las esquinas:** en 208 cartas etiquetadas del dataset, acertó 196, no decidió en 9 y falló en 3. Los tonos de referencia se midieron en esas mismas fotos, así que el resultado es optimista.
- **Foto de la mesa real:** localizó las 8 cartas en sus 4 orientaciones. Confundió el tipo de 2 hasta corregir una a mano, lo que arregló ambas.
- **Velocidad:** cerca de 0.5 segundos por fotograma en un Intel Core i3-1215U, sin GPU y con otros programas abiertos.
- **Partida en vivo:** la app siguió una partida real con 13 cartas a la vez en la mesa. No se ha medido la precisión en vivo.

## Limitaciones

- Reconoce el tipo de carta, no cuál es. No aplica efectos ni cartas que cuenten por más de un unicornio.
- No ve cartas tapadas, y del descarte solo conoce la de arriba. Si se descarta una carta del mismo tipo que la anterior, solo registra que se retiró de la zona del jugador.
- El mazo está boca abajo y no se sigue.
- Las cartas no deben superponerse ni salirse del tablero.

## Pruebas automáticas

```bash
python -m unittest discover app
```
