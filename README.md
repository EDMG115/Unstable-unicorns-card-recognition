# Unstable Unicorns Card Recognition Using Computer Vision

Computer vision project that detects and classifies cards from the board game **Unstable Unicorns**. It includes a web app that follows a two-player game in real time with a camera above the table.

Built with Python, YOLO11 (Ultralytics), OpenCV and FastAPI.

![Web app following a two-player game](doc/img/partida_app.png)

## Features

- **Card detection:** finds the cards in photos, videos or a live camera and sorts them into seven types.
- **Live game tracking:** counts each player's unicorns, shows the top card of the discard pile and logs every move.
- **Board calibration:** corrects the perspective from the four corners of the board.
- **Color calibration:** fixing one misread card adjusts the colors to your camera and lighting.
- **Labeled dataset:** 100 photos with 281 hand-labeled cards, in YOLO format.

The app and the detailed documentation are in Spanish.

## Requirements

- Python 3.12 or later, with pip
- Git
- A webcam, only for live use

A GPU is optional. On an Intel Core i3-1215U without one, the app takes about 0.5 seconds per frame.

## Installation

```bash
git clone https://github.com/EDMG115/IA-Imagenes_Unicornios_Magicos.git
cd IA-Imagenes_Unicornios_Magicos
pip install -r requirements-app.txt
python app/server.py
```

Open <http://localhost:8000>.

## Following a game

1. Place the camera above the board, pointing straight down. The reference setup is a 49.5 × 33 cm board with the camera at 66 cm.
2. Click **Iniciar cámara** (start camera) and allow access.
3. Under **Ajustes** (settings), drag the four points to the corners of the board.
4. If a card has the wrong type, click it and choose the right one.

| Player A | Center | Player B |
|---|---|---|
| Up to two rows, on the left | Discard pile and deck | Up to two rows, on the right |

Browsers only allow camera access on `localhost` or over HTTPS. If the camera does not open, close any other tab or program that is using it.

## Command-line detector

Run it from `my_model/`:

| Source | Command |
|---|---|
| Image or folder | `python yolo_detect.py --model my_model.pt --source ../data/images` |
| Video | `python yolo_detect.py --model my_model.pt --source video.mp4` |
| USB camera | `python yolo_detect.py --model my_model.pt --source usb0 --resolution 1280x720` |

Press **Q** to quit, **S** to pause and **P** to save the image as `capture.png`. With images, any other key moves on to the next one.

## Dataset and model

| ID | Class | Meaning | Labeled cards |
|---:|---|---|---:|
| 0 | Instantáneo | Instant | 23 |
| 1 | Mejora | Upgrade | 33 |
| 2 | Desventaja | Downgrade | 38 |
| 3 | Magia | Magic | 57 |
| 4 | Unicornio mágico | Magical Unicorn | 63 |
| 5 | Unicornio básico | Basic Unicorn | 36 |
| 6 | Unicornio bebé | Baby Unicorn | 31 |

The model is YOLO11s, trained for 60 epochs at 640 px. It reached 1.000 mAP50 and 0.981 mAP50-95, but on only 10 validation images, none of which contain an Upgrade card. Treat these figures as a rough guide, not as real-world accuracy.

## Limitations

- It recognizes the type of a card, not which card it is, so it does not apply card effects.
- It cannot see covered cards, and it does not track the deck.

## Scripts

| Command | Action |
|---|---|
| `python app/server.py` | Starts the web app |
| `python -m unittest discover app` | Runs the tests |
| `python convertir.py` | Converts the Label Studio export to YOLO format (set `MEDIA_DIR` first) |

## Structure

```text
IA-Imagenes_Unicornios_Magicos/
├── app/                # Web app
│   ├── server.py       # Server
│   ├── vision.py       # Card detection and type
│   ├── game.py         # Tracking and game state
│   └── static/         # Web page
├── my_model/           # Trained model, training results and yolo_detect.py
├── data/               # Dataset in YOLO format
├── imagenes/           # Original photos
├── doc/                # Documentation and screenshots
├── etiquetado.json     # Label Studio annotations
└── convertir.py        # Label Studio to YOLO converter
```

## Documentation

- [Web app](doc/app.md): setup, how it works and tests
- [Dataset](doc/datos.md): classes, label format and data split
- [Step-by-step guide](doc/guia.md): from taking the photos to running the model
- [Results](doc/resultados.md): training parameters, metrics and limitations

## Credits

The training notebook and `yolo_detect.py` are by Evan Juras, [EJ Technology Consultants](https://www.ejtech.io), from [Train-and-Deploy-YOLO-Models](https://github.com/EdjeElectronics/Train-and-Deploy-YOLO-Models).

This is an unofficial project. Unstable Unicorns and its artwork belong to their respective owners.

## Author

Edwin David Morales Guevara ([EDMG115](https://github.com/EDMG115))
