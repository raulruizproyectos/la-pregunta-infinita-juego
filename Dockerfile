FROM python:3.12-slim
WORKDIR /app
COPY app.py .
COPY public ./public
ENV PORT=8080 DATA_DIR=/data PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 --no-create-home app && mkdir -p /data && chown app:app /data
EXPOSE 8080
# Arranca como root solo para dar /data al usuario app (volumen ya existente)
# y baja privilegios antes de ejecutar el juego.
CMD ["sh","-c","chown -R app:app /data 2>/dev/null; exec setpriv --reuid=app --regid=app --clear-groups python3 app.py"]
