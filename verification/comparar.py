"""Genera la comparación B0/B1 en Markdown a partir de la evidencia archivada."""

import csv
from collections import Counter
from pathlib import PurePosixPath

from parser.normalizar import RAIZ, normalizar
from verification.baselines import (
    CONFIRMAR, REFUTAR, REVISAR, b1_cabecera, b1_frontal_externo, b1_identificacion,
)

CABECERAS = "Cabeceras HTTP"
IDENTIFICACION = "Identificación Nmap"
FRONTAL = "Atribución al frontal"
FAMILIAS = (CABECERAS, IDENTIFICACION, FRONTAL)
NIKTO = "2026-11-21-nikto-cabeceras"
NGINX = "2026-11-21-nginx-tanda2"
PROXY = "2026-11-21-http-con-proxy"
S13 = "2026-11-21-s13"
CONTROLES_HTTP = {
    "S02": (18082, "X-Content-Type-Options"),
    "S04": (18084, "Referrer-Policy"),
    "S06": (18086, "Content-Security-Policy"),
}


def leer_csv(nombre):
    with (RAIZ / "data" / nombre).open(encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


def clave_nikto(escenario, puerto, id_nikto, metodo, ruta, cabecera):
    return (NIKTO + "-r03", escenario, int(puerto), id_nikto, metodo, ruta, cabecera)


def clave_nmap(fila, campo):
    return fila["corrida"], fila["escenario"], int(fila["puerto"]), campo


def referencias():
    """Solo para adjudicar y enlazar el resultado, nunca como entrada de las reglas."""
    indice = {}

    def agregar(clave, fila, etiqueta, evidencia, valor=None, reporte=None):
        if clave in indice:
            raise ValueError(f"referencia duplicada: {clave}")
        if fila[etiqueta] not in {"SUSTENTADO", "DESCARTADO", "INDETERMINADO"}:
            raise ValueError(f"etiqueta de referencia no reconocida: {clave}")
        if not all((RAIZ / ruta).is_file() for ruta in evidencia):
            raise ValueError(f"falta evidencia de referencia para {clave}")
        indice[clave] = {
            "etiqueta": fila[etiqueta], "motivo": fila["motivo"], "evidencia": evidencia,
            "valor": valor, "reporte": reporte, "rol": fila.get("rol"),
        }

    for fila in leer_csv(f"{NIKTO}.csv"):
        carpeta = f"scans/evidencia/{NIKTO}-r03/{fila['escenario']}"
        clave = clave_nikto(*(fila[k] for k in ("escenario", "puerto", "id_nikto", "metodo", "ruta", "cabecera")))
        agregar(clave, fila, "etiqueta", (f"{carpeta}/curl.stdout.txt", f"{carpeta}/nginx.stdout.txt"),
                reporte=f"{carpeta}/nikto.json")
    for fila in leer_csv(f"{NGINX}-nmap.csv"):
        agregar(clave_nmap(fila, fila["campo_xml"]), fila, "etiqueta", (fila["evidencia"],),
                fila["valor_reportado"], fila["reporte"])
    for fila in leer_csv(f"{PROXY}-atribucion.csv"):
        agregar(clave_nmap(fila, "producto_del_frontal"), fila, "etiqueta_atribucion",
                (fila["evidencia_puerto"], fila["evidencia_configuracion"], fila["evidencia_version"]),
                fila["producto_nmap"], fila["reporte"])
    for fila in leer_csv(f"{S13}-atribucion-revision.csv"):
        origen = f"scans/evidencia/{fila['corrida']}/{fila['escenario']}/inventario/origen-version.stdout.txt"
        agregar(clave_nmap(fila, "producto_del_frontal"), fila, "etiqueta_referencia_final",
                (fila["evidencia_puerto"], fila["evidencia_configuracion"], origen),
                fila["producto_nmap"], fila["reporte_nmap"])
    return indice


def decisiones():
    """Evalúa los casos del manifiesto in situ en los archivos, antes de leer sus etiquetas."""
    for fila in normalizar():
        valor = fila["afirmacion"]["valor"]
        campo = fila["afirmacion"]["campo"]
        if fila["corrida"] == NIKTO + "-r03":
            aviso = fila["evidencia"]["aviso"]
            clave = clave_nikto(fila["escenario"], fila["puerto"], aviso["id"], aviso["method"],
                               aviso["url"], fila["cabecera"])
            yield CABECERAS, clave, fila, valor, b1_cabecera(fila)
        elif fila["corrida"] == NGINX + "-r02":
            yield IDENTIFICACION, clave_nmap(fila, campo), fila, f"{campo} = {valor}", b1_identificacion(fila)
        elif fila["corrida"] in {PROXY, S13 + "-r02"} and campo == "service/@product":
            # Derivación explícita del ejercicio, no una afirmación literal de Nmap.
            yield FRONTAL, clave_nmap(fila, "producto_del_frontal"), fila, f"El frontal HTTP es {valor}.", b1_frontal_externo(fila)


def comparar():
    predicciones = list(decisiones())
    indice = referencias()
    claves = set()
    for familia, clave, fila, afirmacion, b1 in predicciones:
        if clave in claves:
            raise ValueError(f"observación repetida con la misma clave de comparación: {clave}")
        claves.add(clave)
        referencia = indice.get(clave)
        if referencia is None or referencia["reporte"] != fila["reporte"] or (
            referencia["valor"] is not None and referencia["valor"] != fila["afirmacion"]["valor"]
        ):
            raise ValueError(f"no coincide la referencia con el reporte normalizado: {clave}")
        yield familia, fila, afirmacion, CONFIRMAR, b1, referencia
    if indice.keys() - claves:
        raise ValueError(f"referencias sin observación normalizada: {sorted(indice.keys() - claves)}")


def resultado(decision, etiqueta):
    if decision == REVISAR:
        return "Abstención"
    if etiqueta == "INDETERMINADO":
        return "No adjudicable"
    esperado = CONFIRMAR if etiqueta == "SUSTENTADO" else REFUTAR
    return "Acierto" if decision == esperado else "Error"


def link(ruta, texto=None):
    return f"[{texto or PurePosixPath(ruta).name}](../{ruta})"


def celda(texto):
    return str(texto).replace("|", r"\|").replace("\n", " ")


def renglon(*celdas):
    return "| " + " | ".join(celda(c) for c in celdas) + " |"


def controles():
    for escenario, (puerto, cabecera) in CONTROLES_HTTP.items():
        carpeta = f"scans/evidencia/{NIKTO}-r03/{escenario}"
        yield (
            escenario, puerto, f"{cabecera} presente", "Sin aviso para esa cabecera",
            f"{carpeta}/curl.stdout.txt",
        )
    for fila in leer_csv(f"{NGINX}-condiciones.csv"):
        deteccion = fila["deteccion_nmap"]
        if deteccion != "si":
            estado = "Sin versión reportada" if deteccion == "no" else "No evaluado por el escáner"
            yield fila["escenario"], fila["puerto"], (
                f"`{fila['condicion']}` = `{fila['estado_observado']}`"
            ), estado, fila["evidencia"]


def generar():
    filas = list(comparar())
    yield "# Comparación reproducible: B0 y B1"
    yield ""
    yield "Generado desde la raíz del repositorio con `python3 -B -m verification.comparar`."
    yield ""
    yield (
        "Se evaluaron afirmaciones con referencia existente, no todas las observaciones normalizadas. "
        "B0 acepta el aviso o la identificación reportada; solo en el ejercicio de proxy se prueba "
        "además «producto del reporte = producto del frontal». `REVISAR` es una abstención de B1, no "
        "un descarte ni una etiqueta de referencia. Estos resultados no comparan M1."
    )
    yield ""
    yield "| Familia | Evidencia permitida a B1 | Relación con la referencia |"
    yield "| --- | --- | --- |"
    yield renglon(CABECERAS, "H1: `curl` HTTP 200 con el mismo objetivo, puerto, método, ruta y esquema. "
                  "Presente → refutar; ausente → confirmar; no comparable → revisar.",
                  "La referencia usa el mismo `curl` y la configuración de Nginx. "
                  "El acuerdo muestra que la regla reproduce el control compartido; no es validación independiente.")
    yield renglon(IDENTIFICACION, "I1: `nginx -v` vinculado al puerto publicado. Coincide → confirmar; "
                  "difiere → refutar; sin vínculo o sin inventario → revisar.",
                  "La referencia usa el mismo inventario. El resultado muestra verificación con acceso interno; "
                  "no mide la capacidad de verificar desde afuera.")
    yield renglon(FRONTAL, "P1: huella de Nmap y respuesta HTTP externa; ni el producto reportado "
                  "ni `Server` prueban por sí solos qué proceso recibe la conexión → revisar.",
                  "El inventario y la topología se reservan para adjudicar. "
                  "En S13 tampoco se lee el veredicto del verificador externo previo.")
    for familia in FAMILIAS:
        yield ""
        yield f"## {familia}"
        yield ""
        if familia == CABECERAS:
            yield ("Nikto 2.6.1, comprobación **adaptada** para `GET /` (no el plugin completo). "
                   "Se verifica solo la ausencia; no su impacto o aplicabilidad. HSTS no aplica al HTTP por IP de la corrida.")
        elif familia == IDENTIFICACION:
            yield "Solo producto y versión en S07–S08. No se infiere un CVE ni se evalúa el estado del puerto."
        else:
            yield ("La afirmación es derivada. Descartarla en S12 o S13 no refuta la huella observada de Apache. "
                   "S13 ocupa una sola fila; su revisión externa y la referencia de inventario tienen distinto alcance.")
        yield ""
        yield "| Caso | Afirmación evaluada | Fuente y ubicación | B0 | B1 y evidencia usada | Referencia final y evidencia |"
        yield "| --- | --- | --- | --- | --- | --- |"
        for grupo, fila, afirmacion, b0, b1, ref in filas:
            if grupo != familia:
                continue
            caso = f"{fila['escenario']}:{fila['puerto']}"
            if ref["rol"]:
                caso += f" ({ref['rol']})"
            b1_enlaces = " · ".join(link(r) for r in b1.evidencia)
            ref_enlaces = " · ".join(link(r) for r in ref["evidencia"])
            yield renglon(
                caso, afirmacion, f"{link(fila['reporte'])} `{fila['ubicacion']}`",
                f"{b0} · {resultado(b0, ref['etiqueta']).lower()}",
                f"{b1.estado} · {resultado(b1.estado, ref['etiqueta']).lower()}. "
                f"{b1.motivo} {b1_enlaces}".rstrip(),
                f"{ref['etiqueta']}. {ref['motivo']} {ref_enlaces}",
            )
    yield ""
    yield "## Lectura por familia"
    yield ""
    yield ("Son conteos descriptivos de afirmaciones, no observaciones independientes. "
           "Cabeceras: 3 avisos de contraste de tres pares y 12 repeticiones de dos ausencias de fondo. "
           "Identificación: 3 afirmaciones de un par de configuraciones. "
           "Proxy: 3 escenarios relacionados, no tres configuraciones independientes. "
           "No se agregan los conteos ni se estiman precisión, recall o F1 como si las filas fueran independientes.")
    yield ""
    yield "| Familia | Baseline | Aciertos | Errores | Abstenciones | No adjudicables |"
    yield "| --- | --- | ---: | ---: | ---: | ---: |"
    for familia in FAMILIAS:
        grupo = [fila for fila in filas if fila[0] == familia]
        for baseline in ("B0", "B1"):
            conteo = Counter(resultado(b0 if baseline == "B0" else b1.estado, ref["etiqueta"])
                             for _, _, _, b0, b1, ref in grupo)
            yield renglon(familia, baseline, *(conteo[k] for k in ("Acierto", "Error", "Abstención", "No adjudicable")))
    yield ""
    yield "## Controles sin una afirmación que verificar"
    yield ""
    yield ("Se leen aparte: una cabecera presente sin aviso no es un hallazgo refutado; "
           "la versión omitida en S08 es una no identificación, y los perfiles TLS no se evaluaron con el escáner.")
    yield ""
    yield "| Caso | Condición observada | Detección | Evidencia |"
    yield "| --- | --- | --- | --- |"
    for escenario, puerto, condicion, deteccion, evidencia in controles():
        yield renglon(f"{escenario}:{puerto}", condicion, deteccion, link(evidencia))


if __name__ == "__main__":
    print("\n".join(generar()))
