"""Sitio mínimo de laboratorio (SOR2, S38/S39).

Sirve los archivos reales de SOR2_RAIZ. Para cualquier otra ruta devuelve una
página "no encontrada" con un token CSRF nuevo en cada respuesta. Lo único que
cambia entre escenarios es el estado de esa página, según SOR2_MODO:
  catchall -> 200 (soft-404)
  estricto -> 404
"""
import html
import os
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

RAIZ = Path(os.environ.get("SOR2_RAIZ", "/srv/sitio")).resolve()
MODO = os.environ["SOR2_MODO"]
if MODO not in ("catchall", "estricto"):
    sys.exit(f"SOR2_MODO inválido: {MODO!r}")
ESTADO_AUSENTE = 200 if MODO == "catchall" else 404
TIPOS = {".html": "text/html; charset=utf-8", ".txt": "text/plain; charset=utf-8"}

PLANTILLA = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Huerta comunitaria</title>
</head>
<body>
  <h1>Huerta comunitaria</h1>
  <p>No encontramos esa página. Podés dejarnos un mensaje.</p>
  <form method="post" action="/contacto">
    <input type="hidden" name="csrf" value="{token}">
    <textarea name="mensaje"></textarea>
    <button>Enviar</button>
  </form>
</body>
</html>
"""


def resolver(ruta_url):
    ruta = unquote(urlsplit(ruta_url).path)
    if ruta.endswith("/"):
        ruta += "index.html"
    candidato = (RAIZ / ruta.lstrip("/")).resolve()
    if candidato != RAIZ and RAIZ not in candidato.parents:
        return None
    return candidato if candidato.is_file() else None


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "sor2-huerta/1"
    sys_version = ""

    def do_GET(self):
        archivo = resolver(self.path)
        if archivo is not None:
            estado, cuerpo = 200, archivo.read_bytes()
            tipo = TIPOS.get(archivo.suffix, "application/octet-stream")
            origen = str(archivo)
        else:
            estado = ESTADO_AUSENTE
            cuerpo = PLANTILLA.format(token=html.escape(secrets.token_urlsafe(24))).encode()
            tipo = TIPOS[".html"]
            origen = "PLANTILLA"
        self._origen = origen
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_request(self, code="-", size="-"):
        origen = getattr(self, "_origen", "-")
        sys.stdout.write(
            '%s "%s" %s host="%s" agente="%s" archivo="%s"\n'
            % (self.client_address[0], self.requestline, code,
               self.headers.get("Host", "-") if self.headers else "-",
               self.headers.get("User-Agent", "-") if self.headers else "-", origen)
        )
        sys.stdout.flush()


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Manejador).serve_forever()
