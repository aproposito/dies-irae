# Dies irae

PWA para aprender a cantar el *Dies irae* gregoriano: partitura con la nota iluminada al sonar, letra en latín, pronunciación romana, significado palabra por palabra, repaso de memoria y pistas MP3. Funciona en el ordenador y en el teléfono, también sin conexión.

App: https://aproposito.github.io/dies-irae/

## En el iPhone

1. Abre la app en Safari, pulsa **Compartir** y **Añadir a pantalla de inicio**.
2. Ábrela desde el icono y, en **Pistas**, pulsa **Guardar para usar sin conexión**.

El progreso se guarda solo en cada dispositivo.

## Contenido

- `index.html`, `estilo.css`, `app.js`: la app. `datos.js` se genera.
- `audio/<voz>/NN.mp3`: una estrofa por archivo. `pistas/`: pistas largas.
- `herramientas/`: genera audio y datos desde la partitura (`build.py`; `check.py` mide afinación e inteligibilidad). Requiere Python 3.11, ffmpeg, numpy, scipy, soundfile, pyworld, torch y torchaudio 2.6 y edge-tts.

Al cambiar archivos de la app, subir el número de `APP` en `service-worker.js`. Al regenerar audio, subir también el de `AUDIO` (y el nombre de la caché en `app.js`).

## Fuentes

Melodía y texto: *Graduale Romanum*, transcripción de Andrew Hinkley en GregoBase ([1198](https://gregobase.net/chant/1198), cotejada con [3441](https://gregobase.net/chant/3441)). Voces sintéticas a partir de Microsoft Edge TTS, con la melodía aplicada por programa. Traducción propia.
