# La Pregunta Infinita

**Un dato. Una pregunta infinita.**

La Pregunta Infinita es un proyecto de divulgación hecho por apasionados de estos temas, como hobby y sin afán de lucro. Somos amateurs con muchas ganas de compartir preguntas que nos hacen pensar y de acercarlas a cualquiera, sin tecnicismos innecesarios.

Publicamos vídeos cortos y contenido en redes sociales sobre ciencia, física cuántica, astronomía y cosmología, conciencia, filosofía, el universo, el tiempo y la realidad.

Este repositorio contiene su página web: una portada con **El viaje**, un dato con su fuente y su pregunta, vídeos y redes. Funciona en móvil, tableta y ordenador, sin instalar nada y sin registro.

## El viaje

Un viaje de dos minutos en nave: la Tierra de noche, Júpiter, los anillos de Saturno, un agujero de gusano, un agujero negro y un mundo desconocido. Se maneja con un dedo, el ratón o las flechas.

Pasa cerca de los planetas para coger velocidad: cuanto más te acercas, más corres; si te acercas demasiado, caes. Dos relojes comparan el tiempo a bordo y en la Tierra.

También hay un juego de preguntas: cinco frases por partida, de una lista de 67, para distinguir hecho, hipótesis y filosofía.

La canción del canal suena de fondo solo si se toca el altavoz.

Cada afirmación lleva su sello:

- **HECHO**: está comprobado.
- **HIPÓTESIS**: podría ser; falta probarlo.
- **FILOSOFÍA**: es una idea para pensar.

Es un modelo artístico con distancias acortadas. Los hallazgos se guardan solo en el dispositivo de cada persona.

## Ejecutar en local

Requiere Python 3.12 o compatible:

```bash
PORT=8080 DATA_DIR=./data python3 app.py
```

Después abre `http://localhost:8080`. Estado: `/healthz` responde `{"ok": true, "version": "v26-musica-antes"}`.

## Ejecutar con Docker

```bash
docker build -t la-pregunta-infinita .
docker run --rm -p 8080:8080 -v pregunta-infinita-data:/data la-pregunta-infinita
```

Escucha en el puerto **8080**. El volumen **`/data`** guarda el ranking de versiones anteriores y debe conservarse entre despliegues.

`PUBLIC_URL` (opcional) fija la dirección que sale al compartir el enlace, por ejemplo `https://ejemplo.org`. Sin ella se usa la del propio servidor.

## Licencias

Ver `public/licencias.txt` (three.js, postprocessing, Marcellus e imágenes de la NASA).
