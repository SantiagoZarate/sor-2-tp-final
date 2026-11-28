"""S41: servidor estático de Python que se anuncia como Apache 2.4.49.

Solo cambia la cabecera Server; el resto es http.server de la biblioteca estándar.
"""
import functools
import http.server

BANNER = "Apache/2.4.49 (Unix)"


class Manejador(http.server.SimpleHTTPRequestHandler):
    def version_string(self):
        return BANNER


if __name__ == "__main__":
    manejador = functools.partial(Manejador, directory="/srv/sitio")
    http.server.ThreadingHTTPServer(("0.0.0.0", 80), manejador).serve_forever()
