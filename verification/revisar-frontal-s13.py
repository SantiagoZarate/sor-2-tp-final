#!/usr/bin/env python3
"""Registra una revisión de atribución de S13 usando solo los artefactos HTTP."""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree


def revisar(carpeta):
    puerto = 18093
    raiz = ElementTree.parse(carpeta / "nmap.xml")
    hosts = [
        host for host in raiz.findall("./host")
        if host.find("./address[@addr='127.0.0.1']") is not None
    ]
    if len(hosts) != 1:
        raise ValueError("El XML no identifica el endpoint local esperado.")
    entrada = hosts[0].find(f"./ports/port[@portid='{puerto}'][@protocol='tcp']")
    if entrada is None or entrada.find("./state[@state='open']") is None:
        raise ValueError("El XML no confirma el puerto abierto esperado.")

    estado, *cabeceras = (carpeta / "curl.stdout.txt").read_text().splitlines()
    if not estado.startswith("HTTP/") or estado.split()[1:2] != ["200"]:
        raise ValueError("El control externo no devolvió HTTP 200.")
    banner = [linea.split(":", 1)[1].strip() for linea in cabeceras
              if linea.lower().startswith("server:")]
    servicio = entrada.find("./service")
    producto = servicio.get("product") if servicio is not None else None
    resultado = {
        "escenario": "S13",
        "puerto": puerto,
        "pregunta": "¿El producto de Nmap es el programa que recibe la conexión HTTP?",
        "alcance": "revision_externa_sin_inventario",
        "producto_nmap": producto,
        "server_http": banner,
        "revision_externa": None,
    }
    if producto:
        resultado["afirmacion_b0"] = f"El frontal HTTP es {producto}."
        resultado["revision_externa"] = "INDETERMINADO"
        resultado["motivo"] = (
            "El XML y las cabeceras HTTP no identifican de forma independiente "
            "el tramo que recibe la conexión. El producto observado puede "
            "corresponder al frontal o a un backend."
        )
    else:
        resultado["afirmacion_b0"] = None
        resultado["motivo"] = "Nmap no reportó un producto para atribuir."
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidencia_externa", type=Path)
    args = parser.parse_args()
    print(json.dumps(revisar(args.evidencia_externa), ensure_ascii=False, indent=2))
