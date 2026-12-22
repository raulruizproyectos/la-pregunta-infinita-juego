# La Pregunta Infinita — Juego

**Un dato. Una pregunta infinita.**

La Pregunta Infinita es un proyecto de divulgación hecho por apasionados de estos temas, como hobby y sin afán de lucro. Somos amateurs con muchas ganas de compartir preguntas que nos hacen pensar y de acercarlas a cualquiera, sin tecnicismos innecesarios.

Publicamos vídeos cortos y contenido en redes sociales sobre ciencia, física cuántica, astronomía y cosmología, conciencia, filosofía, el universo, el tiempo y la realidad.

Este repositorio contiene la página web del juego de La Pregunta Infinita: una forma sencilla y divertida de seguir explorando esos temas desde el móvil, la tableta o el ordenador. Dos formas de jugar, un mismo universo: pensar… y devorar.

## Jugar

👉 **https://n8n-pregunta-infinita-juego.b5xbaf.easypanel.host/**

Funciona en móvil, tableta y ordenador, sin instalar nada.

## Los dos juegos

### Preguntas de hoy

Cinco preguntas al día para distinguir qué está comprobado, qué podría ser y qué es una idea para pensar:

- **HECHO** — está comprobado.
- **HIPÓTESIS** — podría ser; falta probarlo.
- **FILOSOFÍA** — es una idea para pensar.

Hay **100 preguntas** repartidas en cinco temas. Cada sesión muestra cinco y rota sin repetir hasta completar el ciclo. El juego guarda los aciertos por tema y por tipo de respuesta.

### DEVORA

Eres un agujero negro desde el primer segundo. Devora asteroides, planetas y estrellas, crece de etapa en etapa y cómete a los agujeros negros rivales cuando igualas o superas su masa.

Incluye:

- tres corazones e impacto sin bloqueo;
- impulso con botón, doble toque o tecla Espacio;
- escudo, imán gravitatorio y tiempo lento;
- misiones cortas, combos y eventos cósmicos;
- aviso cuando se acerca un rival mayor;
- mecánica **COLAPSO**: 90 segundos por etapa, devorar suma tiempo y subir de etapa reinicia el reloj;
- pantalla final de **GAME OVER** y ranking.

## Ranking y privacidad

El ranking es compartido y se guarda en SQLite. Solo se almacena el nombre que escribe cada jugador, el modo, la puntuación, el nivel, la duración y la fecha de la partida. No se piden cuentas, correos ni datos personales.

El servidor limita nombres, puntuaciones imposibles y envíos repetidos para reducir trampas y saturación.

## Seguir La Pregunta Infinita

Estamos en varias redes para que cada persona nos siga donde le resulte más cómodo:

- Instagram: https://www.instagram.com/la_pregunta_infinita/
- YouTube: https://www.youtube.com/@la_pregunta_infinita
- TikTok: https://www.tiktok.com/@la_pregunta_infinita
- Threads: https://www.threads.com/@la_pregunta_infinita
- X: https://x.com/PreguntaInf

## Tecnología

- Frontend web compilado en `public/`.
- Servidor Python 3.12 sin dependencias externas en `app.py`.
- Ranking SQLite.
- Docker para despliegue reproducible.
- Diseño responsive para móvil y escritorio, con audio generado en el navegador.
- Portada como landing completa a página entera, sin ventana interna ni desplazamiento anidado: cabecera, juegos, clasificación y redes fluyen en un solo scroll, igual en móvil y en ordenador.

## Ejecutar en local

Requiere Python 3.12 o compatible:

```bash
PORT=8080 DATA_DIR=./data python3 app.py
```

Después abre `http://localhost:8080`.

Comprobación de estado:

```bash
curl http://localhost:8080/healthz
```

Respuesta esperada:

```json
{"ok": true, "version": "v20-fondo-fijo-visible", "questions": 100}
```

## Ejecutar con Docker

```bash
docker build -t la-pregunta-infinita-juego .
docker run --rm -p 8080:8080 -v pregunta-infinita-data:/data la-pregunta-infinita-juego
```

La aplicación escucha en el puerto **8080** y guarda el ranking en **`/data`**. Ese volumen debe conservarse entre despliegues para no perder las puntuaciones.

## Desplegar en EasyPanel desde GitHub

1. En EasyPanel, abre el servicio `pregunta-infinita-juego`.
2. En **Source**, elige **GitHub** y selecciona este repositorio y la rama `main`.
3. En **Build**, elige **Dockerfile** con la ruta `Dockerfile`.
4. Mantén el dominio actual y el puerto interno **8080**.
5. Mantén el volumen persistente montado en **`/data`**.
6. Pulsa **Deploy**.
7. Comprueba `/healthz` y abre la página para verificar que se ve la versión nueva.

Las actualizaciones futuras se hacen subiendo los cambios a `main` y volviendo a desplegar, o activando el despliegue automático si se desea.

## Estructura

```text
.
├── Dockerfile
├── README.md
├── app.py
└── public/
    ├── index.html
    └── assets/
        ├── index-*.css
        └── index-*.js
```

## Estado

Versión preparada: **v19**. La web pública puede seguir mostrando una versión anterior hasta completar el despliegue desde GitHub y verificar `/healthz`.
