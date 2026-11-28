"""Normaliza los reportes archivados, sin consultar el laboratorio."""

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

RAIZ = Path(__file__).resolve().parents[1]
MANIFIESTO = RAIZ / "parser/reportes.csv"
CABECERA_NIKTO = re.compile(r"Suggested security header missing: ([a-zA-Z0-9-]+)\.")
CAMPOS_NMAP = {
    "name": "servicio_reportado",
    "product": "producto_reportado",
    "version": "version_reportada",
}
# Clasificación por ID nativo de Nikto 2.6.1. No interpreta aplicabilidad: eso lo fija
# verification/reglas-adjudicacion.md. El JSON puede traer el ID como número (999977).
AVISOS_NIKTO = {
    "003012": ("listado_directorios", "listado_directorio"),
    "007302": ("identificacion_recurso_http", "recurso_publico_reportado"),
    "999984": ("etag", "etag_inodo"),
    "999990": ("metodos_http", "metodos_anunciados"),
    "400000": ("metodos_http", "metodo_anunciado"),
    "400001": ("metodos_http", "metodo_anunciado"),
    "400002": ("metodos_http", "metodo_anunciado"),
    "999977": ("metodos_http", "webdav_anunciado"),
    "999995": ("metodos_http", "metodo_probado"),
    "999994": ("metodos_http", "metodo_probado"),
    "000434": ("metodos_http", "trace_activo"),
    "600050": ("identificacion_servicio", "version_obsoleta"),
}


@dataclass(frozen=True)
class Fuente:
    corrida: str
    escenario: str
    herramienta: str
    reporte: str
    servicio_contexto: str = ""
    campos_nmap: str = ""

    def campos(self):
        """Atributos de `service` que se tratan como afirmaciones; por defecto, producto y versión."""
        return tuple((self.campos_nmap or "product version").split())

    def base(self):
        return {
            "corrida": self.corrida,
            "escenario": self.escenario,
            "herramienta": self.herramienta,
            "reporte": self.reporte,
        }


def presentes(datos, *campos):
    return {campo: datos[campo] for campo in campos if datos.get(campo) is not None}


def normalizar_nmap(archivo, base, campos=("product", "version")):
    xml = ET.parse(archivo).getroot()
    if xml.tag != "nmaprun" or xml.get("scanner") != "nmap":
        raise ValueError("no es un XML nativo de Nmap")
    fin = xml.find("./runstats/finished")
    if fin is not None and fin.get("exit", "success") != "success":
        raise ValueError("Nmap registró una ejecución fallida")
    if "start" in xml.attrib:
        base = {**base, "fecha_utc": datetime.fromtimestamp(int(xml.get("start")), timezone.utc).isoformat()}

    for h, host in enumerate(xml.findall("host"), 1):
        activo = next(
            (a.get("addr") for a in host.findall("address") if a.get("addrtype") in {"ipv4", "ipv6"}),
            None,
        )
        for p, port in enumerate(host.findall("./ports/port"), 1):
            servicio = port.find("service")
            if servicio is None:
                continue
            contexto = presentes(
                {"activo": activo, "servicio": servicio.get("name"), "transporte": port.get("protocol")},
                "activo", "servicio", "transporte",
            )
            if "portid" in port.attrib:
                contexto["puerto"] = int(port.get("portid"))
            evidencia = {"service": dict(servicio.attrib)}
            estado = port.find("state")
            if estado is not None:
                evidencia["state"] = dict(estado.attrib)
            cpe = [item.text for item in servicio.findall("cpe") if item.text is not None]
            if cpe:
                evidencia["cpe"] = cpe
            for atributo in campos:
                tipo = CAMPOS_NMAP[atributo]
                if not servicio.get(atributo):
                    continue
                yield {
                    **base, **contexto,
                    "categoria": "identificacion_servicio",
                    "tipo_observacion": tipo,
                    "afirmacion": {"campo": f"service/@{atributo}", "valor": servicio.get(atributo)},
                    "ubicacion": f"/nmaprun/host[{h}]/ports/port[{p}]/service/@{atributo}",
                    "evidencia": evidencia,
                }


def normalizar_nikto(archivo, base, servicio_contexto=""):
    objetivos = json.loads(archivo.read_text(encoding="utf-8"))
    if not isinstance(objetivos, list):
        raise ValueError("se esperaba el arreglo nativo de objetivos de Nikto 2.6.1")
    for i, objetivo in enumerate(objetivos):
        if not isinstance(objetivo, dict) or not isinstance(objetivo.get("vulnerabilities"), list):
            raise ValueError(f"objetivo {i} sin arreglo de avisos de Nikto")
        contexto = {}
        activo = objetivo.get("ip") or objetivo.get("host")
        if activo is not None:
            contexto["activo"] = activo
        if objetivo.get("port") is not None:
            contexto["puerto"] = int(objetivo["port"])
        if servicio_contexto:
            contexto.update(servicio=servicio_contexto, origen_servicio="manifiesto")
        if objetivo.get("start_time"):
            inicio = datetime.strptime(objetivo["start_time"], "%Y-%m-%d %H:%M:%S %z")
            contexto["fecha_utc"] = inicio.astimezone(timezone.utc).isoformat()
        for j, aviso in enumerate(objetivo["vulnerabilities"]):
            if not isinstance(aviso, dict) or not isinstance(aviso.get("msg"), str) or not aviso["msg"]:
                raise ValueError(f"aviso sin mensaje en /{i}/vulnerabilities/{j}")
            cabecera = CABECERA_NIKTO.fullmatch(aviso["msg"])
            id_nikto = None if aviso.get("id") is None else str(aviso["id"]).zfill(6)
            categoria, tipo, detalle = "sin_clasificar", "aviso_nikto", {}
            if id_nikto is not None:
                detalle["id_nikto"] = id_nikto
            if cabecera:
                categoria, tipo = "cabeceras_http", "ausencia_cabecera"
                detalle["cabecera"] = cabecera[1].lower()
            elif id_nikto in AVISOS_NIKTO:
                categoria, tipo = AVISOS_NIKTO[id_nikto]
            yield {
                **base, **contexto, **detalle,
                "categoria": categoria,
                "tipo_observacion": tipo,
                "afirmacion": {"campo": "msg", "valor": aviso["msg"]},
                "ubicacion": f"/{i}/vulnerabilities/{j}/msg",
                "evidencia": {**presentes(objetivo, "ip", "host", "server_banner"),
                              "aviso": presentes(aviso, *aviso)},
            }


def leer_fuentes(manifiesto=MANIFIESTO):
    with manifiesto.open(encoding="utf-8", newline="") as archivo:
        fuentes = [Fuente(**fila) for fila in csv.DictReader(archivo)]
    if len({fuente.reporte for fuente in fuentes}) != len(fuentes):
        raise ValueError("el manifiesto contiene reportes repetidos")
    return fuentes


def normalizar(manifiesto=MANIFIESTO, escenario=None):
    fuentes = [f for f in leer_fuentes(manifiesto) if escenario is None or f.escenario == escenario]
    if not fuentes:
        raise ValueError(f"sin fuentes para {escenario or 'el manifiesto'}")
    observaciones = []
    for fuente in fuentes:
        archivo = RAIZ / fuente.reporte
        if not archivo.resolve().is_relative_to(RAIZ / "scans/evidencia"):
            raise ValueError(f"reporte fuera de scans/evidencia: {fuente.reporte}")
        try:
            if fuente.herramienta == "nmap":
                observaciones.extend(normalizar_nmap(archivo, fuente.base(), fuente.campos()))
            elif fuente.herramienta == "nikto":
                observaciones.extend(normalizar_nikto(archivo, fuente.base(), fuente.servicio_contexto))
            else:
                raise ValueError(f"herramienta no soportada: {fuente.herramienta}")
        except (OSError, ValueError, ET.ParseError) as error:
            raise ValueError(f"{fuente.reporte}: {error}") from error
    return observaciones


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--escenario", help="limita la salida a un escenario del manifiesto")
    args = cli.parse_args()
    try:
        observaciones = normalizar(escenario=args.escenario)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    for fila in observaciones:
        print(json.dumps(fila, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
