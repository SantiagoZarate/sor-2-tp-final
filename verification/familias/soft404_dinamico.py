"""Familia «Recursos reportados (soft-404 dinámico)»: corridas S36–S39 (r01 y r02).

Adjudica los avisos del plugin `tests` de Nikto que afirman que un recurso existe
(T2, «el recurso nombrado existe y se sirve en esa ruta») con los criterios de
docs/escenarios-soft404-dinamico.md. Los controles ya están archivados en cada corrida;
este módulo no hace solicitudes ni ejecuta comandos. r01 (Docker sobre macOS) y r02 (VM Debian
del laboratorio) son réplicas del mismo escenario: la clave incluye la corrida, la unidad no.

Uso: python3 -B -m verification.familias.soft404_dinamico --referencias
"""

import argparse
import csv
import hashlib
import re
import sys
from collections import Counter
from functools import lru_cache
from urllib.parse import unquote, urlsplit

from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR, Decision

FAMILIA = "Recursos reportados (soft-404 dinámico)"
CORRIDAS = ("2026-11-26-soft404-dinamico-r01", "2026-11-27-soft404-dinamico-r02")
# Un CSV por corrida; el de r01 conserva su nombre original.
REFERENCIAS = (
    "data/2026-11-26-soft404-dinamico-referencias.csv",
    "data/2026-11-27-soft404-dinamico-r02-referencias.csv",
)
REFERENCIA_DE = dict(zip(CORRIDAS, REFERENCIAS))
COLUMNAS = (
    "clave", "corrida", "escenario", "grupo", "unidad", "tipo", "ligada_a", "herramienta", "id",
    "metodo", "ruta", "valor_reportado", "reporte", "ubicacion", "etiqueta", "motivo", "evidencia",
)
# Grupos del diseño (pares de una misma base, R5): misma configuración de Nginx o misma app.py.
GRUPOS = {"S36": "nginx", "S37": "nginx", "S38": "python", "S39": "python"}
RESERVA = "reserva-con-token"
ARCHIVO_REAL = "archivo-real"
# Avisos que nombran una cabecera HTTP sobre `/`. En db_tests de Nikto 2.6.1 (SHA-256 en
# insumos.stdout.txt), 007342 y 007352 usan `!HEADER:...` en lugar de `CODE:200`: evalúan la
# respuesta de la portada, no la existencia de un recurso. La base no se copió a la corrida, así
# que la selección se hace con lo que sí está archivado: el mensaje y la ruta del aviso.
CABECERA = re.compile(r"\bheader\b", re.IGNORECASE)

B1_REGLA = (
    "S1: solo columnas crudas del control archivado (`control-avisos`: estado y SHA-256 crudo de "
    "la ruta informada y de su repetición, estado de la ruta aleatoria y, desde r02, SHA-256 crudo "
    "de la ruta aleatoria) y los cuerpos crudos de `control-cuerpos/` cuando existen. Cuerpo crudo "
    "de la ruta informada idéntico al de la ruta aleatoria, con el mismo estado → refutar. El cuerpo "
    "crudo cambia entre los dos GET idénticos → revisar (contenido dinámico). Cuerpo estable y "
    "distinto de la ruta aleatoria (otro estado, o cuerpo crudo distinto) → confirmar. Sin SHA-256 "
    "ni cuerpo crudo de la ruta aleatoria y con el mismo estado (r01), sin control vinculado o con "
    "un estado distinto de 200 → revisar."
)
B1_RELACION = (
    "B1 comparte con la referencia los mismos GET de `control-soft404.py` (ruta informada, "
    "repetición y ruta aleatoria). La referencia agrega la normalización que conoce el token, el "
    "árbol con SHA-256, el registro de acceso y la configuración; B1 no los lee. El acuerdo en los "
    "casos estables muestra que la regla reproduce el control compartido, no una validación independiente."
)


# --- Lectura de evidencia (punto único, para poder auditar qué archivos lee cada función) ---

def leer_archivo(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def texto(path):
    datos = leer_archivo(path)
    return datos.decode("utf-8") if datos is not None else ""


def relativa(path):
    return path.relative_to(RAIZ).as_posix()


def carpeta(corrida):
    return RAIZ / "scans/evidencia" / corrida


def comando(path):
    return next((l.removeprefix("comando: ") for l in texto(path).splitlines()
                 if l.startswith("comando: ")), "")


@lru_cache(maxsize=None)
def control(corrida, escenario):
    """Filas del TSV de control-soft404.py por número de aviso (orden del JSON nativo).

    Devuelve también la base HTTP del comando, para comprobar que el control apuntó al puerto
    del escenario. Si el control no terminó bien, no hay filas. Las columnas se leen por nombre:
    r02 agrega `sha_crudo_ausente` al final y r01 no la tiene.
    """
    directorio = carpeta(corrida) / escenario
    if texto(directorio / "control-avisos.exit.txt").strip() != "0":
        return "", {}
    lineas = [l for l in texto(directorio / "control-avisos.stdout.txt").splitlines()
              if l and not l.startswith("#")]
    if not lineas:
        return "", {}
    columnas = lineas[0].split("\t")
    filas = {}
    for linea in lineas[1:]:
        valores = linea.split("\t")
        if len(valores) == len(columnas):
            fila = dict(zip(columnas, valores))
            filas[int(fila["n"])] = fila
    partes = comando(directorio / "control-avisos.comando.txt").split()
    base = next((p for p in partes if p.startswith("http://")), "")
    return base, filas


def fila_control(observacion):
    """Fila del control vinculada al aviso por posición, id, ruta y puerto; o None."""
    aviso = observacion["evidencia"]["aviso"]
    posicion = re.fullmatch(r"/0/vulnerabilities/(\d+)/msg", observacion.get("ubicacion", ""))
    if not posicion:
        return None
    base, filas = control(observacion["corrida"], observacion["escenario"])
    fila = filas.get(int(posicion[1]) + 1)
    esperado = f"http://{observacion['activo']}:{observacion['puerto']}"
    if fila is None or base != esperado or fila["id"] != str(aviso.get("id")) or fila["url"] != aviso.get("url"):
        return None
    return fila


def cuerpo(corrida, escenario, n, rol):
    path = carpeta(corrida) / escenario / "control-cuerpos" / f"{int(n):04d}-{rol}.cuerpo"
    return path, leer_archivo(path)


def sha(datos):
    return hashlib.sha256(datos).hexdigest()


# --- Selección de la familia ---

def de_la_corrida(observaciones):
    return [o for o in observaciones if o.get("corrida") in CORRIDAS]


def es_cabecera(observacion):
    aviso = observacion["evidencia"]["aviso"]
    return aviso.get("url") == "/" and bool(CABECERA.search(aviso.get("msg", "")))


def motivo_exclusion(observacion):
    if observacion.get("herramienta") != "nikto" or observacion.get("tipo_observacion") != "aviso_nikto":
        return "No es un aviso del plugin `tests` de Nikto."
    aviso = observacion["evidencia"]["aviso"]
    if aviso.get("method") != "GET":
        return "Fuera del alcance de la corrida (`CHECKMETHODS=GET`)."
    if es_cabecera(observacion):
        return ("Aviso de cabecera sobre `/`: el mensaje nombra una cabecera HTTP y no afirma que exista "
                "un recurso (regla `!HEADER:` en db_tests 2.6.1). Pertenece a la familia de cabeceras (T1); "
                "el control de cuerpos no lo adjudica.")
    if observacion["escenario"] not in GRUPOS:
        return "Escenario sin grupo definido en el diseño."
    return ""


def excluidas(observaciones):
    return [(o, m) for o in de_la_corrida(observaciones) if (m := motivo_exclusion(o))]


# --- Inventario interno (solo para unidad y referencia, nunca para B1) ---

@lru_cache(maxsize=None)
def inventario(corrida, escenario):
    """Raíz del sitio (del comando `find <raíz> -type f`) y {ruta absoluta: SHA-256}."""
    directorio = carpeta(corrida) / escenario
    partes = comando(directorio / "archivos.comando.txt").split()
    raiz = partes[partes.index("find") + 1] if "find" in partes else ""
    archivos = {}
    if texto(directorio / "archivos.exit.txt").strip() == "0":
        for linea in texto(directorio / "archivos.stdout.txt").splitlines():
            suma, _, ruta = linea.partition("  ")
            if re.fullmatch(r"[0-9a-f]{64}", suma):
                archivos[ruta] = suma
    return raiz.rstrip("/"), archivos


def en_arbol(corrida, escenario, url):
    """(ruta absoluta, SHA-256 o None, ¿hay archivos bajo esa ruta como directorio?)."""
    raiz, archivos = inventario(corrida, escenario)
    ruta = raiz + unquote(urlsplit(url).path)
    prefijo = ruta.rstrip("/") + "/"
    return ruta, archivos.get(ruta), any(r.startswith(prefijo) for r in archivos)


def unidad(observacion):
    """Mecanismo × escenario. No incluye la corrida: r02 replica el mismo escenario (R5)."""
    _, suma, _ = en_arbol(observacion["corrida"], observacion["escenario"],
                          observacion["evidencia"]["aviso"]["url"])
    return f"{observacion['escenario']}·{ARCHIVO_REAL if suma else RESERVA}"


def clave_de(corrida, escenario, id_nikto, metodo, ruta):
    """(escenario, id, método, ruta) es único en cada nikto.json de una corrida."""
    return "·".join((corrida, escenario, "nikto", str(id_nikto), metodo, ruta))


def clave(observacion):
    aviso = observacion["evidencia"]["aviso"]
    return clave_de(observacion["corrida"], observacion["escenario"], aviso["id"], aviso["method"], aviso["url"])


def afirmaciones(observaciones):
    salida = []
    for o in de_la_corrida(observaciones):
        if motivo_exclusion(o):
            continue
        aviso = o["evidencia"]["aviso"]
        salida.append({
            "clave": clave(o),
            "fila": o,
            "texto": (f"En esta instancia, el recurso que nombra la regla {aviso['id']} "
                      f"(«{aviso['msg']}») existe y se sirve en GET {aviso['url']}."),
            "tipo": "T2",
            "grupo": GRUPOS[o["escenario"]],
            "unidad": unidad(o),
            "ligada_a": "",
        })
    return salida


# --- B1: solo evidencia externa cruda ---

def b1(fila):
    corrida, escenario = fila["corrida"], fila["escenario"]
    directorio = carpeta(corrida) / escenario
    evidencia = [relativa(directorio / "control-avisos.stdout.txt")]
    regla = "S1 · cuerpo crudo frente a ruta aleatoria y repetición"
    control_fila = fila_control(fila)
    if control_fila is None:
        return Decision(REVISAR, regla, "No hay un control archivado vinculado al aviso.", tuple(evidencia))
    n = control_fila["n"]
    estado, estado_ausente = control_fila["estado_informada"], control_fila["estado_ausente"]
    if estado != "200":
        return Decision(REVISAR, regla, f"La ruta informada respondió {estado}; la regla solo cubre 200.",
                        tuple(evidencia))
    sha_inf = control_fila["sha_crudo_informada"]
    ruta_inf, crudo_inf = cuerpo(corrida, escenario, n, "informada")
    ruta_aus, crudo_aus = cuerpo(corrida, escenario, n, "ausente")
    # SHA-256 crudo de la ruta aleatoria: columna del control (r02) o, si falta (r01), el del cuerpo
    # archivado, que solo cuenta si el cuerpo de la ruta informada es el mismo que midió el control.
    sha_aus = control_fila.get("sha_crudo_ausente") or None
    if sha_aus is None and crudo_inf is not None and crudo_aus is not None and sha(crudo_inf) == sha_inf:
        sha_aus = sha(crudo_aus)
    if sha_aus is not None:
        evidencia += [relativa(p) for p, datos in ((ruta_inf, crudo_inf), (ruta_aus, crudo_aus)) if datos is not None]
        if estado == estado_ausente and sha_inf == sha_aus:
            return Decision(REFUTAR, regla, "Mismo estado y mismo cuerpo crudo que una ruta aleatoria inexistente.",
                            tuple(evidencia))
    if sha_inf != control_fila["sha_crudo_repeticion"]:
        return Decision(REVISAR, regla, "El cuerpo crudo cambia entre dos GET idénticos (contenido dinámico).",
                        tuple(evidencia))
    if estado != estado_ausente:
        return Decision(CONFIRMAR, regla, f"Cuerpo estable; la ruta aleatoria responde {estado_ausente}, no {estado}.",
                        tuple(evidencia))
    if sha_aus is not None:
        return Decision(CONFIRMAR, regla, "Cuerpo estable y distinto del cuerpo crudo de una ruta aleatoria.",
                        tuple(evidencia))
    return Decision(REVISAR, regla, "Cuerpo estable, pero no se archivó el cuerpo crudo de la ruta aleatoria.",
                    tuple(evidencia))


# --- Referencia: controles independientes, incluidos los internos ---

@lru_cache(maxsize=None)
def agente_nikto(corrida):
    for linea in texto(carpeta(corrida) / "alcance.txt").splitlines():
        if linea.startswith("agente_nikto="):
            return linea.split("=", 1)[1]
    return ""


@lru_cache(maxsize=None)
def registro(corrida, escenario):
    """{url pedida por Nikto: {(estado, archivo resuelto)}} desde el registro de acceso."""
    directorio = carpeta(corrida) / escenario
    if texto(directorio / "acceso.exit.txt").strip() != "0":
        return {}
    patron = re.compile(r'"GET (\S+) HTTP/1\.[01]" (\d{3}) .*?agente="([^"]*)" archivo="([^"]*)"')
    resueltos = {}
    for linea in texto(directorio / "acceso.stdout.txt").splitlines():
        m = patron.search(linea)
        if m and m[3] == agente_nikto(corrida):
            resueltos.setdefault(m[1], set()).add((m[2], m[4]))
    return resueltos


@lru_cache(maxsize=None)
def reserva(corrida, escenario):
    """(archivo de reserva en el registro, prueba en la configuración) o ("", "") si no hay."""
    directorio = carpeta(corrida) / escenario
    nginx = re.search(r"try_files \$uri (/\S+);", texto(directorio / "nginx-config.stdout.txt"))
    if nginx:
        raiz, _ = inventario(corrida, escenario)
        return raiz + nginx[1], f"`try_files $uri {nginx[1]}` en nginx -T"
    if re.search(r"^SOR2_MODO=catchall$", texto(directorio / "app-config.stdout.txt"), re.MULTILINE):
        return "PLANTILLA", "`SOR2_MODO=catchall` (rutas ausentes → 200 con la plantilla)"
    return "", ""


def evidencia_referencia(corrida, escenario, n=None):
    directorio = carpeta(corrida) / escenario
    nombres = ["control-avisos.stdout.txt", "archivos.stdout.txt", "acceso.stdout.txt"]
    nombres.append("nginx-config.stdout.txt" if (directorio / "nginx-config.stdout.txt").is_file()
                   else "app-config.stdout.txt")
    rutas = [directorio / nombre for nombre in nombres]
    if n is not None:
        rutas += [p for rol in ("informada", "repeticion", "ausente")
                  if (p := cuerpo(corrida, escenario, n, rol)[0]).is_file()]
    return " ; ".join(relativa(p) for p in rutas)


def adjudicar(afirmacion):
    fila = afirmacion["fila"]
    corrida, escenario = fila["corrida"], fila["escenario"]
    url = fila["evidencia"]["aviso"]["url"]
    c = fila_control(fila)
    if c is None:
        return ("INDETERMINADO", "No se pudo vincular el aviso con una fila del control archivado.",
                evidencia_referencia(corrida, escenario))
    evidencia = evidencia_referencia(corrida, escenario, c["n"])
    igual = c["estado_informada"] == c["estado_ausente"] and c["sha_norm_informada"] == c["sha_norm_ausente"]
    dinamico = c["sha_crudo_informada"] != c["sha_crudo_repeticion"]
    ruta, suma, es_directorio = en_arbol(corrida, escenario, url)
    resueltos = registro(corrida, escenario).get(url, set())
    archivo_reserva, config = reserva(corrida, escenario)
    n = f"control n={c['n']}"

    if (not igual and c["estado_informada"] == "200" and not dinamico and suma == c["sha_crudo_informada"]
            and resueltos == {("200", ruta)}):
        return "SUSTENTADO", (
            f"{n}: 200 estable y distinto de la ruta aleatoria ({c['estado_ausente']}); el árbol tiene "
            f"{ruta} con el mismo SHA-256 y el registro resuelve la solicitud de Nikto a ese archivo."
        ), evidencia
    if (igual and suma is None and not es_directorio and archivo_reserva
            and resueltos and all(archivo == archivo_reserva for _, archivo in resueltos)):
        return "DESCARTADO", (
            f"{n}: mismo estado ({c['estado_informada']}) y cuerpo normalizado que la ruta aleatoria"
            f"{'; el crudo cambia al repetir (token)' if dinamico else ''}; el árbol no tiene {ruta}; "
            f"el registro resuelve la solicitud de Nikto a {archivo_reserva}, por {config}."
        ), evidencia
    return "INDETERMINADO", (
        f"{n}: control contradictorio (igual_a_ausente={igual}, en_arbol={suma is not None}, "
        f"registro={sorted(resueltos)})."
    ), evidencia


# --- CSV de referencia ---

def fila_csv(afirmacion):
    o = afirmacion["fila"]
    aviso = o["evidencia"]["aviso"]
    etiqueta, motivo, evidencia = adjudicar(afirmacion)
    return {
        "clave": afirmacion["clave"], "corrida": o["corrida"], "escenario": o["escenario"],
        "grupo": afirmacion["grupo"], "unidad": afirmacion["unidad"], "tipo": afirmacion["tipo"],
        "ligada_a": afirmacion["ligada_a"], "herramienta": o["herramienta"], "id": aviso["id"],
        "metodo": aviso["method"], "ruta": aviso["url"], "valor_reportado": aviso["msg"],
        "reporte": o["reporte"], "ubicacion": o["ubicacion"], "etiqueta": etiqueta,
        "motivo": motivo, "evidencia": evidencia,
    }


def escribir_referencias(observaciones=None, corridas=CORRIDAS):
    """Reescribe el CSV de cada corrida pedida; los de las demás quedan intactos."""
    lista = afirmaciones(normalizar() if observaciones is None else observaciones)
    claves = Counter(a["clave"] for a in lista)
    repetidas = [c for c, k in claves.items() if k > 1]
    if repetidas:
        raise ValueError(f"claves repetidas: {repetidas[:5]}")
    todas = []
    for corrida in corridas:
        filas = [fila_csv(a) for a in lista if a["fila"]["corrida"] == corrida]
        with (RAIZ / REFERENCIA_DE[corrida]).open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS, lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(filas)
        todas += filas
    return todas


def referencias():
    salida = {}
    for ruta in REFERENCIAS:
        with (RAIZ / ruta).open(encoding="utf-8", newline="") as archivo:
            salida.update((fila["clave"], fila) for fila in csv.DictReader(archivo))
    return salida


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--referencias", action="store_true", help="reescribe " + ", ".join(REFERENCIAS))
    parser.add_argument("--corrida", choices=CORRIDAS, action="append",
                        help="reescribe solo el CSV de esa corrida (repetible; por omisión, todas)")
    args = parser.parse_args(argv)
    if not args.referencias:
        parser.print_help()
        return 0
    observaciones = normalizar()
    filas = escribir_referencias(observaciones, tuple(args.corrida or CORRIDAS))
    for (corrida, unidad_, etiqueta), total in sorted(
            Counter((f["corrida"], f["unidad"], f["etiqueta"]) for f in filas).items()):
        print(f"{corrida}\t{unidad_}\t{etiqueta}\t{total}")
    print(f"excluidas\t{len(excluidas(observaciones))}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
