"""Detección del escáner frente a las condiciones sembradas (Actividad 7: omisiones del pipeline).

Las comparaciones B0/B1/M1 parten de los avisos: si el escáner calla, el caso no aparece. Este módulo
parte del otro lado, de las condiciones que el laboratorio sembró ([`data/condiciones-sembradas.csv`]),
y calcula si el escáner las reportó leyendo los reportes normalizados. El inventario solo anota la
condición, si está presente y su evidencia; «reportado» no se escribe a mano.

Uso: `python3 -B -m verification.omisiones > results/omisiones.md`
"""

import csv
import importlib
from collections import Counter, defaultdict
from pathlib import Path

from parser.normalizar import normalizar
from verification.comparar_familias import link, renglon

RAIZ = Path(__file__).resolve().parent.parent
INVENTARIO = "data/condiciones-sembradas.csv"
EVIDENCIA = RAIZ / "scans" / "evidencia"


def cargar(ruta=RAIZ / INVENTARIO):
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def corridas_de_familia(modulo, escenario):
    """Corridas de la familia que adquirieron ese escenario (tienen su directorio de evidencia)."""
    return [c for c in modulo.CORRIDAS if (EVIDENCIA / c / escenario).is_dir()]


def detectar(condicion, observaciones, familias):
    """Devuelve `{corrida: reportado}` para la condición, o `{}` si el escáner no la evaluó."""
    regla = condicion["deteccion"]
    escenario = condicion["escenario"]
    if regla == "ninguna":
        return {}
    tipo, _, resto = regla.partition(":")
    if tipo == "nikto":
        id_nikto, _, cabecera = resto.partition(":")
        resultado = {}
        for corrida in condicion["corridas"].split(";"):
            resultado[corrida] = any(
                o["corrida"] == corrida and o["escenario"] == escenario and o.get("id_nikto") == id_nikto
                and (not cabecera or o.get("cabecera") == cabecera)
                for o in observaciones)
        return resultado
    if tipo == "familia":
        modulo = familias[resto]
        t2 = {(a["fila"]["corrida"], a["fila"]["escenario"]) for a in modulo.afirmaciones(observaciones)
              if a["tipo"] == "T2"}
        return {c: (c, escenario) in t2 for c in corridas_de_familia(modulo, escenario)}
    raise ValueError(f"regla de detección desconocida: {regla}")


def etiquetas_t2(modulo, escenario):
    """Etiquetas de referencia de las afirmaciones T2 del escenario, en todas sus corridas."""
    return {f["etiqueta"] for f in modulo.referencias().values()
            if f["escenario"] == escenario and f["tipo"] == "T2"}


def evaluar(inventario=None, observaciones=None):
    inventario = cargar() if inventario is None else inventario
    observaciones = normalizar() if observaciones is None else observaciones
    nombres = {c["deteccion"].split(":")[1] for c in inventario if c["deteccion"].startswith("familia:")}
    familias = {n: importlib.import_module(f"verification.familias.{n}") for n in nombres}
    filas = []
    for condicion in inventario:
        por_corrida = detectar(condicion, observaciones, familias)
        if condicion["cobertura"] == "evaluada" and not por_corrida:
            raise ValueError(f"{condicion['escenario']}: cobertura evaluada sin corridas que leer")
        if len(set(por_corrida.values())) > 1:
            raise ValueError(f"{condicion['escenario']}: las corridas no coinciden en la detección: {por_corrida}")
        reportado = next(iter(por_corrida.values())) if por_corrida else None
        if condicion["deteccion"].startswith("familia:") and reportado:
            etiquetas = etiquetas_t2(familias[condicion["deteccion"].split(":")[1]], condicion["escenario"])
            esperado = {"si": "SUSTENTADO", "no": "DESCARTADO", "desconocido": "INDETERMINADO"}[condicion["presente"]]
            if esperado not in etiquetas or (condicion["presente"] == "no" and "SUSTENTADO" in etiquetas):
                raise ValueError(f"{condicion['escenario']}: el inventario dice presente={condicion['presente']} "
                                 f"y la referencia tiene {sorted(etiquetas)}")
        filas.append({**condicion, "reportado": reportado, "por_corrida": por_corrida})
    return filas


def celda_deteccion(presente, reportado):
    if reportado is None:
        return "No evaluada"
    if presente == "desconocido":
        return "Reportado; presencia desconocida" if reportado else "Sin aviso; presencia desconocida"
    return {("si", True): "VP (detectado)", ("si", False): "**FN (omisión)**",
            ("no", True): "FP (aviso falso)", ("no", False): "VN (silencio correcto)"}[presente, reportado]


def en_universo(fila):
    return fila["reportado"] is not None and fila["presente"] in ("si", "no")


def conteos(filas):
    c = Counter()
    for f in filas:
        if en_universo(f):
            c[f["presente"], f["reportado"]] += 1
    return c


def fmt(numerador, denominador):
    return f"{numerador / denominador:.2f}" if denominador else "—"


def generar(filas=None):
    filas = evaluar() if filas is None else filas
    universo = [f for f in filas if en_universo(f)]
    fuera = [f for f in filas if not en_universo(f)]
    total = conteos(filas)
    omisiones = [f for f in universo if f["presente"] == "si" and not f["reportado"]]

    yield "# Omisiones del escáner: detección frente a condiciones sembradas"
    yield ""
    yield (f"Generado con `python3 -B -m verification.omisiones`. Inventario: {link(INVENTARIO)}. "
           "Responde al punto de la Actividad 7 que pide «considerar también problemas presentes no reportados "
           "por el escáner».")
    yield ""
    yield "## Por qué hace falta"
    yield ""
    yield ("Las comparaciones de [`comparacion-familias.md`](comparacion-familias.md) y "
           "[`comparacion-m1.md`](comparacion-m1.md) parten de los **avisos**: B0, B1 y M1 deciden sobre lo que el "
           "escáner reportó. Si el escáner calla ante un problema real, ese caso no llega a ninguna tabla, y un "
           "recall de 1,00 solo significa que no se perdió nada *de lo reportado*. Para medir el pipeline completo "
           "(escáner + verificación) hay que partir de las **condiciones sembradas** en el laboratorio y ver cuáles "
           "reportó el escáner.")
    yield ""
    yield "Son dos etapas distintas:"
    yield ""
    yield ("- **Detección** (escáner): ¿avisó de la condición? Una omisión es un problema presente sin aviso (FN de "
           "detección). Un aviso sobre una condición ausente es un FP de detección.")
    yield ("- **Verificación** (B0, B1, M1): sobre lo que se avisó, ¿se confirma o se refuta? Sus errores están en "
           "las matrices de las comparaciones.")
    yield ""
    yield ("Un problema solo llega confirmado al final si las dos etapas aciertan: el recall del pipeline completo "
           "es, como máximo, el recall de detección.")
    yield ""
    yield "## Cómo se mide"
    yield ""
    yield ("- **Unidad:** escenario × condición sembrada. Las réplicas (`r01` en macOS, `r02` en Debian) no suman "
           "casos: el script exige que todas las corridas del escenario coincidan en si hubo aviso.")
    yield ("- **«Presente»** sale del diseño del escenario y de su evidencia (control activo, árbol, `stat`, "
           "cabeceras), anotada en el inventario.")
    yield ("- **«Reportado»** se calcula: en cabeceras, listado y recursos, si el reporte normalizado tiene el ID de "
           "Nikto de la condición en ese escenario; en S28–S48, si la familia tiene alguna afirmación T2 del "
           "escenario. En las familias, además, se comprueba que la referencia coincida con el inventario (un "
           "escenario con la condición presente debe tener un T2 `SUSTENTADO`; uno sin ella, ninguno).")
    yield ("- **Granularidad:** un escenario con la condición presente cuenta como detectado aunque también reciba "
           "avisos falsos (S38 tiene sus dos recursos reales y cientos de rutas soft-404). Esos avisos falsos se "
           "miden en la verificación, no aquí.")
    yield ("- **Universo:** condiciones que el escáner evaluó y cuya presencia se conoce. Las demás se listan "
           "aparte y no entran en las cifras.")
    yield ""
    yield "## Matriz de detección"
    yield ""
    yield ("Filas: condición sembrada. Columnas: qué hizo el escáner. «Recall de detección» = detectados / "
           "presentes; «precisión de detección» = detectados / reportados.")
    yield ""
    yield "| Tanda | Escenarios | Presente y reportado (VP) | Presente sin aviso (FN, omisión) | Ausente y reportado (FP) | Ausente sin aviso (VN) | Recall de detección | Precisión de detección |"
    yield "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    por_tanda = defaultdict(list)
    for f in universo:
        por_tanda[f["tanda"]].append(f)
    for tanda, grupo in list(por_tanda.items()) + [("**Total**", universo)]:
        c = conteos(grupo)
        vp, fn, fp, vn = c["si", True], c["si", False], c["no", True], c["no", False]
        yield renglon(tanda, len(grupo), vp, fn, fp, vn, fmt(vp, vp + fn), fmt(vp, vp + fp))
    yield ""
    vp, fn, fp = total["si", True], total["si", False], total["no", True]
    yield "## Lectura"
    yield ""
    if omisiones:
        yield (f"- **Omisiones:** {len(omisiones)} problema(s) presente(s) sin aviso: "
               f"{', '.join(f['escenario'] for f in omisiones)}. Cada una es un FN del pipeline completo que no "
               "aparece en las comparaciones B0/B1/M1.")
    else:
        yield (f"- **Ninguna omisión.** El escáner avisó de los {vp} problemas presentes del universo. Por eso, en "
               "este laboratorio, los FN del pipeline completo son exactamente los FN de la verificación, los que "
               "muestran las matrices de errores de las comparaciones.")
    yield (f"- **Todos los errores del escáner son avisos falsos:** {fp} escenarios sin el problema recibieron "
           "aviso. Son exactamente los que la verificación tiene que refutar, y donde B0 se equivoca.")
    yield ("- **Es un resultado del diseño, no un mérito del escáner.** Cada condición se sembró donde Nikto mira: "
           "en `GET /`, en rutas de su base (`/docs/`, `/README.md`, `/data/readme.txt`) o en el `Allow` de "
           "`OPTIONS /`. El laboratorio se construyó para tener avisos refutables (FP de detección), no problemas "
           "escondidos. Un recall de detección de 1,00 vale solo dentro de ese universo; un problema fuera de la "
           "cobertura del escáner (escritura habilitada solo en un subdirectorio, un listado en una ruta que Nikto no "
           "prueba) sería una omisión que este laboratorio no mide.")
    yield ""
    yield "## Por escenario"
    yield ""
    yield "| Tanda | Escenario | Condición | Presente | Detección | Corridas | Evidencia |"
    yield "| --- | --- | --- | --- | --- | --- | --- |"
    for f in filas:
        corridas = ", ".join(f"`{c}`" for c in f["por_corrida"]) or "—"
        evidencia = " · ".join(link(r.strip()) for r in f["evidencia"].split(";"))
        yield renglon(f["tanda"], f["escenario"], f["condicion"], f["presente"],
                      celda_deteccion(f["presente"], f["reportado"]), corridas, evidencia)
    yield ""
    yield "## Fuera del universo"
    yield ""
    yield "No entran en las cifras porque el escáner no evaluó la condición o porque su presencia no se conoce:"
    yield ""
    for f in fuera:
        yield f"- **{f['escenario']}** ({f['condicion']}): {f['nota']}"
    yield ("- **Identificación de servicios (S07, S08, S40–S46) y atribución al frontal (S11–S13):** no son "
           "problemas presentes o ausentes sino afirmaciones sobre la identidad del servicio. Que Nmap no muestre "
           "la versión en S08 es lo correcto, porque el servidor la oculta (`server_tokens off`): no hay nada que "
           "omitir. Los errores de identidad (banners falsos en S41 y S46) ya son `DESCARTADO` en las comparaciones.")
    yield ""


def main():
    for linea in generar():
        print(linea)


if __name__ == "__main__":
    main()
