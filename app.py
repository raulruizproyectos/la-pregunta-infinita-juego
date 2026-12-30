#!/usr/bin/env python3
"""La Pregunta Infinita — web pública (v45, el viaje al centro de la galaxia).

Sirve la portada (index.html) y el viaje (viaje.html), y conserva el ranking de versiones
anteriores en SQLite dentro de DATA_DIR (/data en EasyPanel).
Sin datos personales: solo el nombre que escriba cada jugador y, aparte,
cuántos viajes se hacen cada día (sumas, sin saber de quién).
"""
import gzip, hmac, html, io, ipaddress, json, os, re, sqlite3, sys, threading, time
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = int(os.environ.get("PORT", "8080"))
DATA = os.environ.get("DATA_DIR", "/data")
os.makedirs(DATA, exist_ok=True)
DB = os.path.join(DATA, "ranking.db")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
BAD = ["puta", "puto", "mierda", "cabron", "cabrón", "fuck", "shit", "nazi", "hitler"]
MODES = ("libre", "diario", "preguntas")
last_post = {}


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS scores(
      id INTEGER PRIMARY KEY, name TEXT, mode TEXT, score INTEGER,
      correct INTEGER, total INTEGER, created INTEGER)""")
    cols = {r[1] for r in c.execute("PRAGMA table_info(scores)")}
    for col, ddl in (("level", "INTEGER DEFAULT 0"), ("day", "TEXT"),
                     ("duration", "INTEGER DEFAULT 0")):
        if col not in cols:
            c.execute(f"ALTER TABLE scores ADD COLUMN {col} {ddl}")
    c.commit()
    return c


# --- Contador anónimo: un total por día y suceso. No guarda IP, navegador ni identificadores. ---
SUCESOS = {"despega": "Despegan", "llega": "Llegan", "cae": "Caen", "comparte": "Comparten",
           "reto": "Entran por un reto", "imagen": "Guardan su imagen", "video": "Van a un vídeo", "preguntas": "Abren las preguntas"}
CLAVE = os.environ.get("CLAVE_CUENTAS", "")
frenos, cerrojo = {}, threading.Lock()


def frena(quien, tope):
    """Verdadero si ya ha pasado del tope en este minuto. Solo en memoria."""
    minuto = int(time.time() // 60)
    with cerrojo:
        if frenos.get("minuto") != minuto:
            frenos.clear()
            frenos["minuto"] = minuto
        frenos[quien] = frenos.get(quien, 0) + 1
        return frenos[quien] > tope


def suma(suceso):
    c = sqlite3.connect(DB, timeout=5)
    try:
        c.execute("CREATE TABLE IF NOT EXISTS cuentas(dia TEXT, suceso TEXT, n INTEGER, PRIMARY KEY(dia, suceso))")
        c.execute("INSERT INTO cuentas VALUES(date('now'),?,1) ON CONFLICT(dia,suceso) DO UPDATE SET n=n+1", (suceso,))
        c.commit()
    finally:
        c.close()


def pagina_cuentas(clave=None):
    tabla = ""
    if clave is not None:
        c = sqlite3.connect(DB, timeout=5)
        try:
            filas = c.execute("SELECT dia, suceso, n FROM cuentas WHERE dia >= date('now','-29 days')").fetchall()
        except sqlite3.OperationalError:
            filas = []
        finally:
            c.close()
        dias = sorted({f[0] for f in filas}, reverse=True)
        v = {(f[0], f[1]): f[2] for f in filas}
        tot = {k: sum(v.get((d, k), 0) for d in dias) for k in SUCESOS}
        fila = lambda n, f: f"<tr><th>{n}</th>" + "".join(f"<td>{f(k)}</td>" for k in SUCESOS) + "</tr>"
        tabla = ("<div class=t><table><tr><th>Día</th>" + "".join(f"<th>{t}</th>" for t in SUCESOS.values()) + "</tr>"
                 + fila("30 días", lambda k: tot[k]) + "".join(fila(html.escape(d), lambda k, d=d: v.get((d, k), 0)) for d in dias)
                 + "</table></div>") if dias else "<p>Todavía no hay viajes contados.</p>"
    form = "" if tabla else ("<form method=post action=/cuentas><label>Clave <input type=password name=clave autocomplete=current-password "
                             "required autofocus></label> <button>Ver</button></form>")
    return ("<!doctype html><html lang=es><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            "<meta name=robots content=noindex><title>Viajes</title><style>body{background:#04060f;color:#f4eedf;font:16px/1.5 "
            "system-ui;margin:24px}h1{font-weight:400;color:#fff3d8}.t{overflow:auto}table{border-collapse:collapse}th,td{padding:8px 12px;"
            "text-align:right;border-bottom:1px solid #2a3566;font-weight:400;white-space:nowrap}th:first-child{text-align:left}"
            "input,button{font:inherit;padding:10px 14px}</style><h1>Viajes</h1>" + tabla + form
            + "<p>Solo totales por día. No se guarda quién.</p></html>").encode()


def mode_filter(mode, day):
    """Filas que cuentan para un modo. Las puntuaciones antiguas de
    DEVORA (mode='colapso', v<=14) cuentan como modo libre."""
    if mode == "libre":
        return "mode IN ('libre','colapso')", []
    if day:
        return "mode=? AND day=?", [mode, day]
    return "mode=?", [mode]


def leaderboard(mode, day):
    where, params = mode_filter(mode, day)
    c = db()
    rows = c.execute(
        f"""SELECT id,name,score,COALESCE(NULLIF(level,0),correct,0) AS level,mode,day,created
            FROM scores WHERE {where}
            ORDER BY score DESC, created ASC LIMIT 10""", params).fetchall()
    total = c.execute(f"SELECT COUNT(*) n FROM scores WHERE {where}", params).fetchone()["n"]
    c.close()
    return {
        "scores": [{
            "id": r["id"], "name": r["name"], "score": r["score"],
            "level": r["level"] or 0,
            "mode": "libre" if r["mode"] == "colapso" else r["mode"],
            "day": r["day"],
            "created_at": datetime.fromtimestamp(r["created"] or 0, timezone.utc).isoformat(),
        } for r in rows],
        "total": total,
    }


def submit_score(args, ip):
    now = time.time()
    if len(last_post) > 1000:  # limpieza: no crecer sin límite
        for k in [k for k, t in last_post.items() if now - t > 60]:
            del last_post[k]
    if now - last_post.get(ip, 0) < 3:
        raise ValueError("Espera unos segundos antes de guardar otra puntuación.")
    name = re.sub(r"[<>\x00-\x1f]", "", str(args.get("name", ""))).strip()[:24]
    mode = args.get("mode")
    score, level = args.get("score"), args.get("level")
    day, duration = args.get("day"), args.get("durationSec")
    if len(name) < 2 or any(b in name.lower() for b in BAD) or re.search(r"https?://|www\.", name.lower()):
        raise ValueError("Escribe un nombre de al menos 2 caracteres")
    if mode not in MODES:
        raise ValueError("Modo no válido")
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (score, level, duration)):
        raise ValueError("Puntuación no válida")
    if not (0 <= score <= 2_000_000 and 0 <= level <= 200 and 3 <= duration <= 7200):
        raise ValueError("Puntuación fuera de rango")
    if day is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(day)):
        raise ValueError("Fecha no válida")
    # Plausibilidad de puntuaciones: quiz máx. 750 y nivel = aciertos;
    # DEVORA nivel = clase de agujero negro (1..7).
    max_score = 750 if mode == "preguntas" else 1200 + duration * 420
    max_level = 5 if mode == "preguntas" else 7
    if score > max_score or level > max_level:
        raise ValueError("Esa puntuación no encaja con la partida. Juega otra y vuelve a intentarlo.")
    if mode != "libre" and not day:
        raise ValueError("Falta el día del desafío.")
    last_post[ip] = now
    c = db()
    cur = c.execute(
        "INSERT INTO scores(name,mode,score,correct,total,created,level,day,duration)"
        " VALUES(?,?,?,?,?,?,?,?,?)",
        (name, mode, score, level, 5 if mode == "preguntas" else 0,
         int(now), level, None if mode == "libre" else day, duration))
    c.commit()
    where, params = mode_filter(mode, day)
    rank = c.execute(
        f"SELECT COUNT(*)+1 r FROM scores WHERE {where} AND score>?",
        params + [score]).fetchone()["r"]
    total = c.execute(f"SELECT COUNT(*) n FROM scores WHERE {where}", params).fetchone()["n"]
    c.close()
    return {"id": cur.lastrowid, "rank": rank, "total": total}


CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
       "media-src 'self' data:; object-src 'none'; base-uri 'self'; "
       "form-action 'self'; frame-ancestors 'none'")


# Textos listos en memoria y comprimidos: el código viaja en una cuarta parte.
TEXTOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
          ".txt": "text/plain; charset=utf-8", ".webmanifest": "application/manifest+json; charset=utf-8"}
MEMORIA = {}


def carga_textos():
    for base, _, nombres in os.walk(ROOT):
        for n in nombres:
            ext = os.path.splitext(n)[1]
            if ext in TEXTOS:
                p = os.path.join(base, n)
                with open(p, "rb") as f:
                    b = f.read()
                ruta = "/" + os.path.relpath(p, ROOT).replace(os.sep, "/")
                MEMORIA[ruta] = (TEXTOS[ext], b, gzip.compress(b, 9, mtime=0))


class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".webp": "image/webp", ".woff2": "font/woff2", ".mp3": "audio/mpeg", ".mp4": "video/mp4"}
    server_version = "LaPreguntaInfinita"
    sys_version = ""
    timeout = 10  # conexiones colgadas fuera

    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def list_directory(self, path):  # sin listado de carpetas
        self.send_error(404)
        return None

    def origen(self):
        """Dirección pública para la vista previa al compartir el enlace."""
        fija = os.environ.get("PUBLIC_URL", "").rstrip("/")
        if re.fullmatch(r"https?://[A-Za-z0-9.-]+(:\d+)?", fija):
            return fija
        host = self.headers.get("Host", "")
        if not re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", host):
            return ""
        local = host.split(":")[0] in ("localhost", "127.0.0.1")
        return ("http://" if local else "https://") + host

    def send_head(self):
        ruta = urlparse(self.path).path
        if ruta == "/":
            ruta = "/index.html"
        elif ruta in ("/viaje", "/viaje/"):
            ruta = "/viaje.html"
        if ruta not in MEMORIA:
            return self.trozo(ruta) or super().send_head()
        tipo, plano, comprimido = MEMORIA[ruta]
        usa = "gzip" in self.headers.get("Accept-Encoding", "")
        if ruta == "/index.html":
            plano = plano.replace(b"__ORIGEN__", self.origen().encode())
            comprimido = gzip.compress(plano, 6) if usa else b""
        b = comprimido if usa else plano
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Vary", "Accept-Encoding")
        if usa:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        return io.BytesIO(b)

    def trozo(self, ruta):
        """Parte de un vídeo: el iPhone no reproduce ninguno si el servidor no sabe dar trozos."""
        m = re.fullmatch(r"bytes=(\d{0,12})-(\d{0,12})", self.headers.get("Range", ""))
        if not m or not re.fullmatch(r"/assets/[A-Za-z0-9_-]+\.mp4", ruta) or m.group(0) == "bytes=-":
            return None
        p = os.path.join(ROOT, "assets", ruta.rsplit("/", 1)[1])
        if not os.path.isfile(p):
            return None
        total, (a, z) = os.path.getsize(p), m.groups()
        ini = int(a) if a else max(0, total - int(z))
        fin = min(total - 1, int(z)) if a and z else total - 1
        if ini > fin:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{total}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return io.BytesIO(b"")
        with open(p, "rb") as f:
            f.seek(ini)
            b = f.read(fin - ini + 1)
        self.send_response(206)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Range", f"bytes {ini}-{fin}/{total}")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        return io.BytesIO(b)

    codigo = 0

    def send_response(self, code, message=None):
        self.codigo = code  # un error no se guarda en la caché del navegador
        super().send_response(code, message)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        if urlparse(self.path).path.endswith(".mp4"):
            self.send_header("Accept-Ranges", "bytes")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy",
                         "camera=(), microphone=(), geolocation=(), payment=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Strict-Transport-Security", "max-age=31536000")
        if self.codigo in (200, 206, 304) and urlparse(self.path).path.startswith("/assets/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        else:
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/healthz":
            return self.send_json({"ok": True, "version": "v46-cielo-real"})
        if u.path == "/api/ranking":  # compatibilidad v<=14
            mode = parse_qs(u.query).get("mode", ["preguntas"])[0]
            mode = {"colapso": "libre"}.get(mode, mode)
            if mode not in MODES:
                mode = "preguntas"
            data = leaderboard(mode, None)
            return self.send_json({"ranking": [
                {"name": s["name"], "score": s["score"], "correct": s["level"],
                 "total": 5 if mode == "preguntas" else 0} for s in data["scores"]]})
        if u.path == "/cuentas" and len(CLAVE) >= 12:
            return self.send_pagina(pagina_cuentas())
        return super().do_GET()

    def send_pagina(self, b, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


    def do_POST(self):
        path = urlparse(self.path).path
        ip = self.client_address[0]
        xff = self.headers.get("X-Forwarded-For", "")
        if xff:
            cand = xff.split(",")[-1].strip()
            try:
                ip = str(ipaddress.ip_address(cand))
            except ValueError:
                pass
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > 4000:
                raise ValueError("Datos no válidos")
            crudo = self.rfile.read(n)
            if path == "/cuentas" and len(CLAVE) >= 12:
                dada = parse_qs(crudo.decode()).get("clave", [""])[0]
                if frena(("clave", ip), 8):
                    return self.send_json({"error": "Espera un minuto"}, 429)
                bien = hmac.compare_digest(dada.encode(), CLAVE.encode())
                return self.send_pagina(pagina_cuentas(True) if bien else pagina_cuentas(), 200 if bien else 403)
            d = json.loads(crudo)
            if not isinstance(d, dict):
                raise ValueError("Datos no válidos")
        except Exception:
            return self.send_json({"error": "Datos no válidos"}, 400)
        if path == "/api/viaje":
            if d.get("e") not in SUCESOS or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
                return self.send_json({"error": "Datos no válidos"}, 400)
            if not frena(("viaje", ip), 40):
                try:
                    suma(d["e"])
                except sqlite3.Error:
                    pass
            return self.send_json({"ok": True})
        if path == "/actions":  # protocolo principal de la aplicación
            action, args = d.get("action"), d.get("args") or {}
            try:
                if action == "leaderboard":
                    mode = args.get("mode")
                    if mode not in MODES:
                        raise ValueError("Modo no válido")
                    day = args.get("day")
                    if day is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(day)):
                        raise ValueError("Fecha no válida")
                    return self.send_json({"data": leaderboard(mode, day)})
                if action == "submitScore":
                    return self.send_json({"data": submit_score(args, ip)})
                return self.send_json({"error": "Acción no válida"}, 404)
            except ValueError as e:
                return self.send_json({"error": str(e)}, 400)
        if path == "/api/score":  # compatibilidad v<=14
            mode = {"colapso": "libre"}.get(d.get("mode"), d.get("mode"))
            try:
                r = submit_score({
                    "name": d.get("name"), "mode": mode, "score": d.get("score"),
                    "level": d.get("correct", 0), "day": None,
                    "durationSec": max(3, int(d.get("durationSec", 60))),
                }, ip)
                return self.send_json({"ok": True, "rank": r["rank"]})
            except (ValueError, TypeError) as e:
                return self.send_json({"error": str(e)}, 400)
        return self.send_json({"error": "no"}, 404)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64
    _slots = threading.BoundedSemaphore(64)

    def handle_error(self, request, client_address):  # quien se va a mitad de una descarga no es un fallo
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)

    def process_request(self, request, client_address):
        if not self._slots.acquire(timeout=5):
            request.close()
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


if __name__ == "__main__":
    db().close()
    carga_textos()
    print(f"Escuchando en {PORT}", flush=True)
    Server(("0.0.0.0", PORT), H).serve_forever()
