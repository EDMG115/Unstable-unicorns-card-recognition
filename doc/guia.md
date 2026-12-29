# Guía paso a paso

[← Volver al README](../README.md)

Cómo se construyó el proyecto, de las fotos al modelo funcionando. Para usar el modelo ya entrenado basta con las [instrucciones del README](../README.md#command-line-detector).

El proyecto se hizo en Windows con Anaconda Prompt.

## 1. Reunir imágenes

Se tomaron 100 fotos de las cartas. Conviene variar fondos, ángulos e iluminación, y que se parezcan a las condiciones de uso real. Un buen punto de partida son entre 100 y 200 imágenes.

## 2. Preparar el entorno

1. Descarga [Anaconda](https://www.anaconda.com/download), una distribución de Python orientada a ciencia de datos, e instálala con las opciones predeterminadas. La instalación tardó unos 30 minutos.

   ![Página de descarga de Anaconda](img/anaconda_instalacion.png)
   ![Instalador de Anaconda](img/anaconda_instalacion_setup.png)

2. Abre Anaconda Prompt y crea un entorno:

   ```bash
   conda create --name yolo-env1 python=3.12
   ```

   ![Creación del entorno](img/comando_conda_create.png)

3. Activa el entorno e instala Label Studio:

   ```bash
   conda activate yolo-env1
   pip install label-studio
   ```

   ![Activación del entorno e instalación de Label Studio](img/activacion_e_intalacion_de_label-studio.png)

`conda activate yolo-env1` hace que la terminal use el Python y los paquetes de este proyecto. Hay que ejecutarlo cada vez que se abre una terminal nueva.

## 3. Etiquetar las imágenes

1. Inicia Label Studio, que se abre en `http://localhost:8080`, y crea una cuenta local:

   ```bash
   label-studio start
   ```

   ![Inicio de sesión de Label Studio](img/label_studio_en_local_host.png)

2. Pulsa **Create Project** e importa las fotos en **Data Import**, en tandas de 100 como máximo.

   ![Pantalla inicial de Label Studio](img/label_studio.png)
   ![Carga de las 100 imágenes](img/carga_imagenes.png)

3. En **Labeling Setup**, elige una plantilla de imágenes, borra las etiquetas de ejemplo y agrega las siete clases. Este proyecto usó polígonos; también sirven los rectángulos de **Object Detection**.

   ![Configuración de las siete clases](img/configuracion_label_interface.png)

4. En cada imagen, marca todas las cartas con su clase y pulsa **Submit**.

   ![Etiquetado de una imagen](img/etiquetado.png)
   ![Las 100 imágenes etiquetadas](img/label_studio_etiquetado_listo.png)

5. Pulsa **Export**, elige JSON y guarda el archivo como `etiquetado.json` en la raíz del repositorio.

## 4. Convertir a formato YOLO

En este proyecto, Label Studio solo permitió exportar en JSON. `convertir.py` lo transforma al formato que necesita YOLO.

1. En `convertir.py`, cambia `MEDIA_DIR` por la carpeta `media` de Label Studio en tu equipo.
2. Desde la raíz del repositorio, ejecuta:

   ```bash
   python convertir.py
   ```

El script crea `data/` y `data.zip`. Sobrescribe los archivos existentes, pero no borra los sobrantes de una ejecución anterior.

## 5. Entrenar en Google Colab

Se usó el cuaderno `Train_YOLO_Models.ipynb` del repositorio [Train-and-Deploy-YOLO-Models](https://github.com/EdjeElectronics/Train-and-Deploy-YOLO-Models).

![Cuaderno de Colab](img/cuaderno_colab.png)

1. En el menú del entorno de ejecución, elige una GPU T4 y conéctate. Compruébala con `!nvidia-smi`.
2. Sube `data.zip` y ejecuta los bloques que lo descomprimen y lo dividen en 90 % entrenamiento y 10 % validación.
3. Instala Ultralytics, genera `data.yaml` y revisa que contenga las siete clases.
4. Entrena con YOLO11s, 60 épocas y 640 px.
5. Revisa las predicciones de validación. Si fallan, corrige errores de etiquetado, agrega imágenes o aumenta las épocas.
6. Ejecuta el bloque que empaqueta el modelo y descarga `my_model.zip`.

## 6. Usar el modelo

1. Extrae `my_model.zip` en la carpeta `my_model/`.
2. Con el entorno activo, instala las dependencias desde la raíz del repositorio:

   ```bash
   pip install -r requirements.txt
   ```

   Con una GPU NVIDIA, puedes instalar además PyTorch con CUDA siguiendo las [instrucciones oficiales](https://pytorch.org/get-started-locally/).

3. `yolo_detect.py` ya está en el repositorio. Se descargó con:

   ```bash
   curl -o yolo_detect.py https://www.ejtech.io/code/yolo_detect.py
   ```

4. Entra en `my_model/` y ejecuta el programa. En este proyecto se usó la segunda cámara:

   ```bash
   cd my_model
   python yolo_detect.py --model my_model.pt --source usb1 --resolution 1280x720
   ```

Los demás comandos y las teclas disponibles están en el [README](../README.md#command-line-detector).

---

Las notas originales del proyecto se conservan en [`notas_originales.txt`](notas_originales.txt).
