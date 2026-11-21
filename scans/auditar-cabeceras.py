#!/usr/bin/env python3
"""Comprobación HTTP de solo lectura para los seis escenarios locales S01–S06."""

import http.client
import json
from datetime import datetime, timezone

HOST = "127.0.0.1"
CABECERAS = ("X-Content-Type-Options", "Referrer-Policy", "Content-Security-Policy")


def auditar(numero):
    puerto = 18080 + numero
    caso = {
        "escenario": f"S{numero:02d}",
        "url": f"http://{HOST}:{puerto}/",
        "metodo": "GET",
        "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "avisos": [],
    }
    conexion = http.client.HTTPConnection(HOST, puerto, timeout=5)
    try:
        conexion.request("GET", "/", headers={"User-Agent": "SOR2-auditoria-cabeceras/1"})
        respuesta = conexion.getresponse()
        caso["estado_http"] = respuesta.status
        caso["cabeceras_http"] = respuesta.getheaders()
        if respuesta.status != 200:
            caso["error"] = "No se evaluaron cabeceras: se esperaba HTTP 200."
            return caso
        presentes = {nombre.lower() for nombre, _ in caso["cabeceras_http"]}
        for cabecera in CABECERAS:
            if cabecera.lower() not in presentes:
                caso["avisos"].append(f"Falta {cabecera} en GET /.")
    except (OSError, http.client.HTTPException) as error:
        caso["error"] = str(error)
    finally:
        conexion.close()
    return caso


def main():
    casos = [auditar(numero) for numero in range(1, 7)]
    print(json.dumps({"fuente": "SOR2-auditoria-cabeceras/1", "casos": casos}, indent=2))
    return 1 if any("error" in caso for caso in casos) else 0


if __name__ == "__main__":
    raise SystemExit(main())
