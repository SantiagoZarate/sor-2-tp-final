"""Sitio estático mínimo con biblioteca estándar para los escenarios S34, S35 y S45.

El esquema del ETag se elige con ETAG_ESQUEMA:
- compilacion: "<APP_COMPILACION>-<longitud hex>-<crc32 hex>", como el ETag de
  versión que agregan algunas aplicaciones a sus recursos (S34).
- inodo: "<inodo hex>-<tamaño hex>-<mtime en microsegundos hex>", el mismo
  formato que Apache con FileETag INode MTime Size (S35).
- compilacion-stat: "<APP_COMPILACION en hex>-<tamaño hex>-<mtime en microsegundos hex>".
  Tamaño y mtime son los reales del archivo (coinciden con Content-Length y Last-Modified),
  pero el primer campo es el número de compilación, no el inodo (S45).
"""

import email.utils
import os
import sys
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = "/srv/sitio"
RUTAS = {"/": "index.html", "/index.html": "index.html"}
ESQUEMA = os.environ["ETAG_ESQUEMA"]
COMPILACION = os.environ.get("APP_COMPILACION", "")

if ESQUEMA not in ("compilacion", "inodo", "compilacion-stat"):
    sys.exit(f"ETAG_ESQUEMA desconocido: {ESQUEMA!r}")
if ESQUEMA == "compilacion-stat" and not COMPILACION.isdecimal():
    sys.exit(f"APP_COMPILACION debe ser decimal con ETAG_ESQUEMA=compilacion-stat: {COMPILACION!r}")


def calcular_etag(info, cuerpo):
    if ESQUEMA == "compilacion":
        return f'"{COMPILACION}-{len(cuerpo):x}-{zlib.crc32(cuerpo):08x}"'
    if ESQUEMA == "compilacion-stat":
        return f'"{int(COMPILACION):x}-{info.st_size:x}-{info.st_mtime_ns // 1000:x}"'
    return f'"{info.st_ino:x}-{info.st_size:x}-{info.st_mtime_ns // 1000:x}"'


class Manejador(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def responder(self, con_cuerpo):
        nombre = RUTAS.get(self.path.split("?", 1)[0])
        if nombre is None:
            cuerpo = b"No encontrado\n"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            if con_cuerpo:
                self.wfile.write(cuerpo)
            return
        ruta = os.path.join(RAIZ, nombre)
        with open(ruta, "rb") as archivo:
            info = os.fstat(archivo.fileno())
            cuerpo = archivo.read()
        etag = calcular_etag(info, cuerpo)
        self.etag = etag
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Last-Modified", email.utils.formatdate(info.st_mtime, usegmt=True))
        self.send_header("ETag", etag)
        self.end_headers()
        if con_cuerpo:
            self.wfile.write(cuerpo)

    def handle_one_request(self):
        self.etag = "-"
        super().handle_one_request()

    def do_GET(self):
        self.responder(True)

    def do_HEAD(self):
        self.responder(False)

    def log_request(self, code="-", size="-"):
        print(
            f'{self.client_address[0]} "{self.requestline}" {code} '
            f'host="{self.headers.get("Host", "")}" '
            f'agente="{self.headers.get("User-Agent", "")}" '
            f"etag={self.etag}",
            flush=True,
        )


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Manejador).serve_forever()
