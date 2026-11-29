"""Aplicabilidad de los CVE asociados a los hallazgos (Actividad 4: «revisar aplicabilidad de hallazgos CVE»).

Vincula cada hallazgo que cita un CVE con su puntuación CVSS y con la etiqueta de referencia. Hay dos fuentes:

- los CVE que **cita Nikto** en el campo `references` o en el mensaje de cada aviso;
- los CVE que se asocian **a mano** a un producto y versión informados por Nmap (`CVE_POR_VERSION`). No se
  asignan CVE automáticamente a cada versión, como pide la consigna: solo se lista el caso estudiado.

El CVSS sale de las respuestas de la API 2.0 del NVD guardadas en `data/nvd/` (una por CVE, sin modificar).
El CVSS no se usa para decidir: la etiqueta sigue siendo la de la referencia.

Uso:
    python3 -B -m verification.aplicabilidad_cve > results/aplicabilidad-cve.md
    python3 -B -m verification.aplicabilidad_cve --csv > data/aplicabilidad-cve.csv
"""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from verification.comparar_familias import renglon

RAIZ = Path(__file__).resolve().parent.parent
MANIFIESTO = RAIZ / "parser" / "reportes.csv"
NVD = RAIZ / "data" / "nvd"
CVE = re.compile(r"CVE-\d{4}-\d+")

# Correlación manual de producto y versión (Nmap) con un CVE. Solo el caso que estudia el laboratorio.
CVE_POR_VERSION = {("Apache httpd", "2.4.49"): ["CVE-2021-41773"]}

# Condiciones del CVE que no dependen del hallazgo, revisadas a mano contra la descripción del NVD.
NOTAS = {
    "CVE-2003-1418": "El CVE describe Apache 1.3.22–1.3.27 sobre OpenBSD. Nikto lo cita para cualquier ETag de "
    "tres campos, sin mirar producto ni versión.",
    "CVE-2021-41773": "Afecta a Apache HTTP Server 2.4.49. Para leer archivos fuera del docroot hace falta "
    "además que esos directorios no estén protegidos con `Require all denied`.",
}


def cargar_referencias():
    """Índice (corrida, escenario, herramienta, id, ruta) → fila de referencia."""
    indice = {}
    for ruta in sorted((RAIZ / "data").glob("*-referencias.csv")):
        with open(ruta, newline="", encoding="utf-8") as archivo:
            for fila in csv.DictReader(archivo):
                indice[(fila["corrida"], fila["escenario"], fila["herramienta"], fila["id"], fila["ruta"])] = fila
    return indice


def cvss(cve):
    """Puntuación principal del NVD: la versión más nueva de CVSS que publica el NVD como «Primary»."""
    datos = json.loads((NVD / f"{cve}.json").read_text(encoding="utf-8"))
    registro = datos["vulnerabilities"][0]["cve"]
    for clave, version in (("cvssMetricV31", "3.1"), ("cvssMetricV30", "3.0"), ("cvssMetricV2", "2.0")):
        for metrica in registro.get("metrics", {}).get(clave, []):
            if metrica.get("type") == "Primary":
                base = metrica["cvssData"]
                severidad = base.get("baseSeverity") or metrica.get("baseSeverity")
                return version, base["baseScore"], severidad, datos["timestamp"][:10]
    raise ValueError(f"{cve}: el NVD no publica una puntuación principal")


def citados_por_nikto(referencias):
    with open(MANIFIESTO, newline="", encoding="utf-8") as archivo:
        reportes = [r for r in csv.DictReader(archivo) if r["herramienta"] == "nikto"]
    for reporte in reportes:
        for objetivo in json.loads((RAIZ / reporte["reporte"]).read_text(encoding="utf-8")):
            for aviso in objetivo.get("vulnerabilities", []):
                texto = f"{aviso.get('references') or ''} {aviso.get('msg') or ''}"
                for cve in sorted(set(CVE.findall(texto))):
                    clave = (reporte["corrida"], reporte["escenario"], "nikto", aviso["id"], aviso["url"])
                    yield cve, "Nikto (references)", aviso["id"], aviso["url"], referencias.get(clave)


def asociados_a_version(referencias):
    productos = defaultdict(dict)
    for (corrida, escenario, herramienta, ident, _), fila in referencias.items():
        if herramienta == "nmap" and ident in ("service/@product", "service/@version"):
            productos[(corrida, escenario)][ident] = fila
    for (corrida, escenario), campos in sorted(productos.items()):
        if len(campos) < 2:
            continue
        producto = campos["service/@product"]["valor_reportado"]
        version = campos["service/@version"]["valor_reportado"]
        for cve in CVE_POR_VERSION.get((producto, version), []):
            yield cve, "Nmap -sV (correlación manual)", "service/@version", f"{producto} {version}", campos["service/@version"]


def aplicabilidad(cve, etiqueta):
    if etiqueta == "DESCARTADO":
        return "No aplica: el hallazgo en el que se apoya es falso."
    if etiqueta == "INDETERMINADO":
        return "Sin decidir: el hallazgo base es indeterminado."
    if cve == "CVE-2003-1418":
        return "La condición (inodo en el ETag) está presente, pero el producto y la versión no son los del CVE."
    if cve == "CVE-2021-41773":
        return "Producto y versión afectados. La condición de configuración no se verificó."
    return "Revisar a mano."


def filas():
    referencias = cargar_referencias()
    salida = []
    for origen in (citados_por_nikto(referencias), asociados_a_version(referencias)):
        for cve, fuente, ident, objeto, ref in origen:
            if ref is None:
                raise LookupError(f"{cve} en {ident} {objeto}: no hay fila de referencia")
            version, puntaje, severidad, consulta = cvss(cve)
            salida.append({
                "corrida": ref["corrida"], "escenario": ref["escenario"], "unidad": ref["unidad"],
                "fuente": fuente, "id": ident, "objeto": objeto, "cve": cve,
                "cvss_version": version, "cvss": puntaje, "severidad": severidad, "nvd_consulta": consulta,
                "etiqueta": ref["etiqueta"], "aplicabilidad": aplicabilidad(cve, ref["etiqueta"]),
            })
    return sorted(salida, key=lambda f: (f["unidad"], f["corrida"], f["cve"], f["id"], f["objeto"]))


def resumen(todas):
    """Una fila por unidad y CVE; las réplicas en otra corrida no suman."""
    grupos = defaultdict(list)
    for fila in todas:
        grupos[(fila["unidad"], fila["cve"])].append(fila)
    return grupos


def markdown(todas):
    yield "# Aplicabilidad de los CVE asociados a los hallazgos"
    yield ""
    yield "Generado por `python3 -B -m verification.aplicabilidad_cve`. CVSS: puntuación principal de la API 2.0 del NVD (`data/nvd/`)."
    yield ""
    yield f"- Filas (hallazgo × CVE × corrida): {len(todas)}"
    yield f"- CVE distintos: {len({f['cve'] for f in todas})}"
    unidades = defaultdict(set)
    for f in todas:
        unidades[f["unidad"]].add(f["etiqueta"])
    yield f"- Unidades: {len(unidades)}"
    yield ""
    yield "## Por unidad"
    yield ""
    yield renglon("Unidad", "Fuente", "CVE", "CVSS", "Avisos", "Etiqueta", "Aplicabilidad")
    yield "| --- | --- | --- | --- | ---: | --- | --- |"
    por_unidad = defaultdict(list)
    for (unidad, cve), grupo in resumen(todas).items():
        por_unidad[unidad].append((cve, grupo))
    for unidad in sorted(por_unidad):
        cves = sorted(por_unidad[unidad], key=lambda par: -par[1][0]["cvss"])
        primera = cves[0][1][0]
        etiquetas = {f["etiqueta"] for _, g in cves for f in g}
        avisos = {(f["corrida"], f["id"], f["objeto"]) for _, g in cves for f in g if f["corrida"] == primera["corrida"]}
        if len(cves) == 1:
            cve_txt = cves[0][0]
            cvss_txt = f"{primera['cvss']} ({primera['severidad']}, v{primera['cvss_version']})"
        else:
            puntajes = sorted(g[0]["cvss"] for _, g in cves)
            cve_txt = f"{len(cves)} CVE"
            cvss_txt = f"{puntajes[0]}–{puntajes[-1]}"
        yield renglon(unidad, primera["fuente"], cve_txt, cvss_txt, len(avisos), " / ".join(sorted(etiquetas)), primera["aplicabilidad"])
    yield ""
    yield "## CVE"
    yield ""
    yield renglon("CVE", "CVSS", "Unidades", "Nota")
    yield "| --- | --- | --- | --- |"
    por_cve = defaultdict(set)
    for f in todas:
        por_cve[f["cve"]].add(f["unidad"])
    for cve in sorted(por_cve):
        version, puntaje, severidad, _ = cvss(cve)
        yield renglon(cve, f"{puntaje} ({severidad}, v{version})", ", ".join(sorted(por_cve[cve])), NOTAS.get(cve, ""))


def main(argv):
    todas = filas()
    if "--csv" in argv:
        escritor = csv.DictWriter(sys.stdout, fieldnames=list(todas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(todas)
    else:
        print("\n".join(markdown(todas)))


if __name__ == "__main__":
    main(sys.argv[1:])
