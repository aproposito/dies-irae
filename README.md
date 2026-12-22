# Dies irae

PWA para aprender a cantar el *Dies irae* gregoriano: partitura con la nota iluminada al sonar, letra en latín, pronunciación romana, significado palabra por palabra, repaso de memoria y pistas MP3. Funciona en el ordenador y en el teléfono, también sin conexión.

App: https://aproposito.github.io/dies-irae/

## En el iPhone

1. Abre la app en Safari, pulsa **Compartir** y **Añadir a pantalla de inicio**.
2. Ábrela desde el icono y, en **Pistas**, pulsa **Guardar para usar sin conexión**.

El progreso se guarda solo en cada dispositivo.

## Contenido

- `index.html`, `estilo.css`, `app.js`: la app. `datos.js`: partitura, letra y traducción. `tiempos.js`: instante de cada nota en cada grabación.
- `voces/`: la grabación completa en tres tonos. `pistas/`: pistas con pausas, letra explicada y acompañamiento. `imagenes/`: una lámina por estrofa.
- `herramientas/`: `alinear.py` sitúa cada nota de una grabación (f0 con pyworld), `pistas.py` genera voces, pistas y tiempos, `imagenes.py` recorta las láminas.

Al cambiar archivos de la app, subir el número de `APP` en `service-worker.js`. Al regenerar audio, subir `AUDIO` ahí y `CACHE` en `app.js`.

## Grabaciones propias

La app reconoce dos grabaciones con derechos (abadía de Santa Cecilia y Ensemble Organum) si se cargan desde **Pistas**. Se guardan solo en el dispositivo. **No subirlas al repositorio, que es público**: `.gitignore` las excluye.

## Fuentes y licencias

- Voz: [Verbum Gloriae](https://www.verbumgloriae.es/project/dies-irae/), [copyleft equivalente a CC BY-SA 4.0](https://www.verbumgloriae.es/licencia-copyleft). `voces/` y `pistas/` son adaptaciones (cortes, transporte, narración añadida) y se comparten con licencia CC BY-SA 4.0.
- Imágenes: Jan van Eyck, *La Crucifixión; El Juicio Final*, [The Met](https://www.metmuseum.org/art/collection/search/436282), CC0.
- Melodía y texto: *Graduale Romanum*, transcripción de Andrew Hinkley en GregoBase ([1198](https://gregobase.net/chant/1198), cotejada con [3441](https://gregobase.net/chant/3441)). Traducción propia.
- Narración: Microsoft Edge TTS.
