"""Familia «Identificación de servicios» (S40–S44 y S46), según verification/reglas-adjudicacion.md.

Se adjudican, todas como T2 (R1), las afirmaciones literales de Nmap (`service/@name`,
`@product` y `@version` de `nmap-tabla.xml` y `nmap-sV.xml`) y de Nikto `600050`. Por R3 se
adjudica el software que atiende el puerto, no el texto del banner. Por R4, la versión queda
ligada al producto del mismo XML y el `600050` al producto de `nmap-sV.xml` del mismo
escenario. Los criterios técnicos están en docs/escenarios-identificacion-servicios.md.

Uso: python3 -B -m verification.familias.identificacion_servicios [--referencias [--corrida <corrida>]]
"""

import argparse
import ast
import csv
import re
import shlex
import sys
from collections import Counter
from pathlib import PurePosixPath

from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR, Decision

FAMILIA = "Identificación de servicios"
# r01: Docker sobre macOS (Nmap 7.98 en contenedor); r02: réplica en la VM Debian del laboratorio
# (Nmap 7.95 local), que agrega S46. La unidad R5 no incluye la corrida: r02 repite los mismos
# escenarios y no agrega grupos independientes.
CORRIDAS = ("2026-11-26-identificacion-servicios-r01", "2026-11-27-identificacion-servicios-r02")
# Un CSV por corrida, en el mismo orden que CORRIDAS (el de r01 conserva su nombre original).
REFERENCIAS = (
    "data/2026-11-26-identificacion-servicios-referencias.csv",
    "data/2026-11-27-identificacion-servicios-r02-referencias.csv",
)
COLUMNAS = (
    "clave", "corrida", "escenario", "grupo", "unidad", "tipo", "ligada_a", "herramienta", "id",
    "metodo", "ruta", "valor_reportado", "reporte", "ubicacion", "etiqueta", "motivo", "evidencia",
)
GRUPOS = {
    "S40": "banner-apache", "S41": "banner-apache",
    "S42": "puerto-3306-python", "S43": "puerto-3306-python",
    "S44": "control-mariadb",
    # Solo en r02: banner Apache sobre OpenResty (nginx), HTTP/1.1 con ETag y Accept-Ranges.
    "S46": "banner-apache",
}
SUSTENTADO, DESCARTADO, INDETERMINADO = "SUSTENTADO", "DESCARTADO", "INDETERMINADO"
NOMBRE, PRODUCTO, VERSION = "service/@name", "service/@product", "service/@version"
NIKTO_OUTDATED = "600050"
MECANISMO_NOMBRE = {"table": "nombre-por-tabla", "probed": "sondeo"}
BANNER = "banner"
OUTDATED = re.compile(r"(?P<producto>[A-Za-z][\w.-]*)/(?P<version>[0-9][\w.-]*) appears to be outdated \(current is at least [^)]*\)\.?")

# Software que puede atender un puerto: protocolo que habla y binarios que lo implementan.
# «python-mudo» acepta TCP y nunca responde (lab/identificacion-servicios/python/mudo.py).
# «nginx» incluye OpenResty (S46), cuyo ejecutable es nginx.
IDENTIDADES = {
    "apache": {"nombre": "Apache httpd", "protocolo": "http", "binarios": ("httpd", "apache2")},
    "python-http.server": {"nombre": "http.server de Python", "protocolo": "http", "binarios": ("python3",)},
    "python-mudo": {"nombre": "script mudo de Python", "protocolo": None, "binarios": ("python3",)},
    "nginx": {"nombre": "nginx", "protocolo": "http", "binarios": ("nginx",)},
    "mariadb": {"nombre": "MariaDB", "protocolo": "mysql", "binarios": ("mariadbd",)},
    "mysql": {"nombre": "MySQL", "protocolo": "mysql", "binarios": ("mysqld",)},
}
# Nombres de producto de Nmap (`service/@product`) y de Nikto (`600050`, prefijo de db_outdated).
PRODUCTOS_NMAP = {"Apache httpd": "apache", "SimpleHTTPServer": "python-http.server", "nginx": "nginx",
                  "MariaDB": "mariadb", "MySQL": "mysql"}
PRODUCTOS_NIKTO = {"Apache": "apache", "SimpleHTTP": "python-http.server", "nginx": "nginx"}
# Primer token de la cabecera Server, visto desde afuera.
PRODUCTOS_SERVER = {"Apache": "apache", "SimpleHTTP": "python-http.server", "nginx": "nginx"}
# Scripts del laboratorio montados en /srv (configuración, solo para la referencia).
SCRIPTS_LAB = {
    "/srv/banner_apache.py": ("python-http.server", "lab/identificacion-servicios/python/banner_apache.py"),
    "/srv/mudo.py": ("python-mudo", "lab/identificacion-servicios/python/mudo.py"),
}
# Controles internos que B1 nunca lee (los tests lo verifican sobre `evidencia`).
ARCHIVOS_INTERNOS = ("inventario.", "binarios.", "version.", "escenario.txt", "puerto.")

B1_REGLA = (
    "I2: solo sondas externas archivadas en el escenario (`curl` HTTP, `saludo` TCP y `saludo-http`) "
    "y el texto de los reportes. Nombre: la sonda muestra un protocolo compatible → confirmar; "
    "otro protocolo → refutar; sin respuesta → revisar. Producto, versión y `600050`: `Server` o el "
    "saludo coinciden y nada externo contradice → confirmar; algo externo contradice → refutar; "
    "sin identificación externa → revisar. Nunca inventario, binarios, `version` ni `/proc`."
)
B1_RELACION = (
    "La referencia usa las mismas sondas externas (`curl`, `saludo`, `saludo-http`) como control de "
    "protocolo, además del inventario `/proc`, los binarios y la versión instalada, que B1 no ve. "
    "El acuerdo en el nombre reproduce en parte el control compartido. En producto y versión B1 "
    "confía en el banner: con un banner falsificado (S41, S46) se equivoca por diseño."
)


class FormatoInesperado(ValueError):
    """Un archivo de evidencia existe, pero no tiene el formato esperado."""


# ---------------------------------------------------------------------------
# Lectura prudente de evidencia
# ---------------------------------------------------------------------------

def relativa(path):
    return path.relative_to(RAIZ).as_posix()


def leer(path):
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except UnicodeError as error:
        raise FormatoInesperado(f"{relativa(path)} no es UTF-8") from error


def argumentos(directorio, prefijo):
    texto = leer(directorio / f"{prefijo}.comando.txt")
    if texto is None:
        raise FormatoInesperado(f"falta {prefijo}.comando.txt")
    lineas = [l.removeprefix("comando: ") for l in texto.splitlines() if l.startswith("comando: ")]
    if len(lineas) != 1:
        raise FormatoInesperado(f"{prefijo}.comando.txt no tiene un único comando")
    try:
        return shlex.split(lineas[0])
    except ValueError as error:
        raise FormatoInesperado(f"{prefijo}.comando.txt no se puede separar") from error


def salida_cero(directorio, prefijo):
    codigo = leer(directorio / f"{prefijo}.exit.txt")
    if codigo is None or not re.fullmatch(r"\d+", codigo.strip()):
        raise FormatoInesperado(f"falta o no es válido {prefijo}.exit.txt")
    return codigo.strip() == "0"


def directorio_de(fila):
    return (RAIZ / fila["reporte"]).parent


# ---------------------------------------------------------------------------
# Sondas externas (las usan B1 y la referencia)
# ---------------------------------------------------------------------------

def sonda_curl(directorio):
    """`curl --dump-header -` contra 127.0.0.1. None si no se archivó o no hubo respuesta."""
    if not (directorio / "curl.stdout.txt").is_file():
        return None
    args = argumentos(directorio, "curl")
    url = re.fullmatch(r"http://127\.0\.0\.1:(\d+)/", args[-1]) if args else None
    if not args or args[0] != "curl" or url is None or "--dump-header" not in args \
            or args[args.index("--dump-header") + 1:args.index("--dump-header") + 2] != ["-"]:
        raise FormatoInesperado("curl.comando.txt no es un GET simple con --dump-header -")
    if not salida_cero(directorio, "curl"):
        return {"puerto": int(url[1]), "respuesta": None, "archivo": "curl.stdout.txt"}
    texto = leer(directorio / "curl.stdout.txt").replace("\r\n", "\n")
    bloque, blanco, resto = texto.partition("\n\n")
    lineas = bloque.splitlines()
    estado = re.fullmatch(r"(HTTP/\d(?:\.\d)?) (\d{3})(?: .*)?", lineas[0]) if lineas else None
    if not blanco or resto.strip() or estado is None:
        raise FormatoInesperado("curl.stdout.txt no es una única respuesta HTTP")
    cabeceras = {}
    for linea in lineas[1:]:
        nombre, separador, valor = linea.partition(":")
        if not separador or not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", nombre):
            raise FormatoInesperado("curl.stdout.txt tiene una cabecera mal formada")
        cabeceras.setdefault(nombre.lower(), []).append(valor.strip())
    respuesta = {"version_http": estado[1], "estado": int(estado[2]), "cabeceras": cabeceras}
    return {"puerto": int(url[1]), "respuesta": respuesta, "archivo": "curl.stdout.txt"}


def bytes_literal(texto, archivo):
    try:
        valor = ast.literal_eval(texto)
    except (ValueError, SyntaxError) as error:
        raise FormatoInesperado(f"{archivo}: bytes no legibles") from error
    if not isinstance(valor, bytes):
        raise FormatoInesperado(f"{archivo}: se esperaban bytes")
    return valor


def sonda_saludo(directorio, prefijo):
    """Salida de scans/sonda-saludo.py. None si no se archivó o no conectó."""
    archivo = f"{prefijo}.stdout.txt"
    if not (directorio / archivo).is_file():
        return None
    args = argumentos(directorio, prefijo)
    if len(args) not in (6, 7) or args[:3] != ["python3", "-I", "scans/sonda-saludo.py"] \
            or args[3] != "127.0.0.1" or not args[4].isdigit():
        raise FormatoInesperado(f"{prefijo}.comando.txt no es la sonda de saludo")
    puerto, envia = int(args[4]), len(args) == 7
    if not salida_cero(directorio, prefijo):
        return {"puerto": puerto, "saludo": None, "respuesta": None, "archivo": archivo}
    lineas = leer(directorio / archivo).splitlines()
    esperadas = 6 if envia else 3
    if len(lineas) != esperadas or lineas[0] != f"conectado=127.0.0.1:{puerto}":
        raise FormatoInesperado(f"{archivo} no tiene el formato de la sonda")

    def bloque(cantidad, contenido, nombre):
        n = re.fullmatch(rf"{nombre}_bytes=(\d+) fin=.+ segundos=[0-9.]+", cantidad)
        if n is None or not contenido.startswith(f"{nombre}="):
            raise FormatoInesperado(f"{archivo} no tiene el formato de la sonda")
        datos = bytes_literal(contenido.removeprefix(f"{nombre}="), archivo)
        if len(datos) != min(int(n[1]), 512):
            raise FormatoInesperado(f"{archivo}: la cantidad de bytes no coincide")
        return datos

    saludo = bloque(lineas[1], lineas[2], "saludo")
    respuesta = None
    if envia:
        if not lineas[3].startswith("enviado="):
            raise FormatoInesperado(f"{archivo} no tiene el formato de la sonda")
        respuesta = bloque(lineas[4], lineas[5], "respuesta")
    return {"puerto": puerto, "saludo": saludo, "respuesta": respuesta, "archivo": archivo}


def saludo_mysql(datos):
    """Versión del saludo inicial del protocolo MySQL v10, o None si no lo es."""
    if not datos or len(datos) < 6 or datos[3] != 0 or datos[4] != 0x0A:
        return None
    largo = int.from_bytes(datos[:3], "little")
    fin = datos.find(b"\x00", 5)
    if largo < 2 or fin < 0 or fin > 4 + largo:
        return None
    try:
        return datos[5:fin].decode("ascii")
    except UnicodeDecodeError:
        return None


def sondas(directorio, puerto_publicado=None):
    """Lo que muestran las sondas externas archivadas en el escenario.

    Devuelve protocolos observados, identificaciones externas (identidad, versión, fuente)
    y los archivos usados. Lanza FormatoInesperado si algo no se puede leer con seguridad.
    """
    curl = sonda_curl(directorio)
    saludo = sonda_saludo(directorio, "saludo")
    saludo_http = sonda_saludo(directorio, "saludo-http")
    usadas = [s for s in (curl, saludo, saludo_http) if s is not None]
    puertos = {s["puerto"] for s in usadas}
    if len(puertos) > 1 or (puerto_publicado is not None and puertos - {puerto_publicado}):
        raise FormatoInesperado("las sondas no apuntan al mismo puerto que el aviso")
    protocolos, identificaciones = set(), []
    if curl and curl["respuesta"]:
        protocolos.add("http")
        servidores = curl["respuesta"]["cabeceras"].get("server", [])
        if len(servidores) > 1:
            raise FormatoInesperado("curl.stdout.txt trae más de una cabecera Server")
        for servidor in servidores:
            token = re.match(r"([A-Za-z][\w.-]*)(?:/([0-9][\w.-]*))?", servidor)
            identidad = PRODUCTOS_SERVER.get(token[1]) if token else None
            identificaciones.append((identidad, token[2] if token else None, f"Server: {servidor}"))
    for sonda in (saludo, saludo_http):
        if sonda is None or sonda["saludo"] is None:
            continue
        if sonda["saludo"]:
            version = saludo_mysql(sonda["saludo"])
            if version is None:
                protocolos.add("otro")
                continue
            protocolos.add("mysql")
            mariadb = re.match(r"(\d+(?:\.\d+)+)-MariaDB", version)
            if mariadb:
                identificaciones.append(("mariadb", mariadb[1], f"saludo MySQL «{version}»"))
            else:
                identificaciones.append((None, None, f"saludo MySQL «{version}»"))
        if sonda["respuesta"]:
            protocolos.add("http" if re.match(rb"HTTP/\d", sonda["respuesta"]) else "otro")
    return {
        "protocolos": protocolos,
        "identificaciones": identificaciones,
        "archivos": tuple(relativa(directorio / s["archivo"]) for s in usadas),
    }


def puerto_publicado(fila):
    """Puerto de las sondas: el del aviso si es de Nikto (127.0.0.1); en Nmap, sin fijar."""
    return fila["puerto"] if fila["herramienta"] == "nikto" else None


# ---------------------------------------------------------------------------
# Afirmaciones
# ---------------------------------------------------------------------------

def clave(corrida, escenario, reporte, campo):
    return f"{corrida}·{escenario}·{PurePosixPath(reporte).name}·{campo}"


def campo_de(fila):
    if fila["herramienta"] == "nikto":
        return fila.get("id_nikto")
    return fila["afirmacion"]["campo"]


def motivo_exclusion(fila):
    if fila.get("corrida") not in CORRIDAS:
        return "fuera de las corridas"
    if fila.get("escenario") not in GRUPOS:
        return "escenario sin grupo en esta familia"
    if fila["herramienta"] == "nmap":
        campo = fila["afirmacion"]["campo"]
        if campo not in (NOMBRE, PRODUCTO, VERSION):
            return f"campo de Nmap sin control: {campo}"
        if campo == NOMBRE and fila["evidencia"]["service"].get("method") not in MECANISMO_NOMBRE:
            return "service/@method no reconocido: no se puede fijar el mecanismo"
        return None
    if fila["herramienta"] == "nikto":
        if fila.get("id_nikto") != NIKTO_OUTDATED:
            return f"aviso de Nikto fuera de la familia: {fila.get('id_nikto')}"
        if not OUTDATED.fullmatch(fila["afirmacion"]["valor"]):
            return "600050 con un texto que no identifica producto/versión"
        return None
    return "herramienta fuera de la familia"


def texto_de(fila):
    puerto = f"tcp/{fila['puerto']}"
    valor = fila["afirmacion"]["valor"]
    campo = campo_de(fila)
    if campo == NOMBRE:
        return f"El servicio que atiende {puerto} habla el protocolo {valor}."
    if campo == PRODUCTO:
        return f"El software que atiende {puerto} es {valor}."
    if campo == VERSION:
        producto = fila["evidencia"]["service"].get("product", "(sin producto)")
        return f"El software que atiende {puerto} es {producto} en la versión {valor}."
    aviso = OUTDATED.fullmatch(valor)
    return (f"El software que atiende {puerto} es {aviso['producto']} en la versión {aviso['version']} "
            "(R3; no se adjudica la comparación con db_outdated).")


def mecanismo(fila):
    if campo_de(fila) == NOMBRE:
        return MECANISMO_NOMBRE[fila["evidencia"]["service"]["method"]]
    # Producto, versión y 600050 copian lo que el servidor anuncia (Server o saludo).
    return BANNER


def afirmaciones(observaciones):
    observaciones = list(observaciones)
    propias = [f for f in observaciones if motivo_exclusion(f) is None]
    claves = {(f["corrida"], f["escenario"], PurePosixPath(f["reporte"]).name, campo_de(f)) for f in propias}
    resultado, vistas = [], set()
    for fila in propias:
        corrida, escenario = fila["corrida"], fila["escenario"]
        archivo, campo = PurePosixPath(fila["reporte"]).name, campo_de(fila)
        ligada = ""
        if campo == VERSION and (corrida, escenario, archivo, PRODUCTO) in claves:
            ligada = clave(corrida, escenario, fila["reporte"], PRODUCTO)
        elif campo == NIKTO_OUTDATED and (corrida, escenario, "nmap-sV.xml", PRODUCTO) in claves:
            ligada = clave(corrida, escenario, "nmap-sV.xml", PRODUCTO)
        k = clave(corrida, escenario, fila["reporte"], campo)
        if k in vistas:
            raise ValueError(f"clave repetida: {k}")
        vistas.add(k)
        resultado.append({
            "clave": k, "fila": fila, "texto": texto_de(fila), "tipo": "T2",
            "grupo": GRUPOS[escenario], "unidad": f"{escenario}·{mecanismo(fila)}", "ligada_a": ligada,
        })
    return resultado


def excluidas(observaciones):
    return [(f, m) for f in observaciones if f.get("corrida") in CORRIDAS and (m := motivo_exclusion(f))]


# ---------------------------------------------------------------------------
# B1: solo sondas externas archivadas y el texto de los reportes
# ---------------------------------------------------------------------------

def afirmado(fila):
    """(identidad, versión) que afirma un producto, una versión o un 600050."""
    campo, valor = campo_de(fila), fila["afirmacion"]["valor"]
    if campo == PRODUCTO:
        return PRODUCTOS_NMAP.get(valor), None
    if campo == VERSION:
        return PRODUCTOS_NMAP.get(fila["evidencia"]["service"].get("product")), valor
    aviso = OUTDATED.fullmatch(valor)
    return PRODUCTOS_NIKTO.get(aviso["producto"]), aviso["version"]


def b1(fila):
    directorio = directorio_de(fila)
    campo = campo_de(fila)
    regla = "I2 · sonda externa y banner"
    try:
        externo = sondas(directorio, puerto_publicado(fila))
    except FormatoInesperado as error:
        return Decision(REVISAR, regla, f"Formato de evidencia inesperado: {error}.")
    evidencia, protocolos = externo["archivos"], externo["protocolos"]
    if campo == NOMBRE:
        nombre = fila["afirmacion"]["valor"]
        if nombre not in {i["protocolo"] for i in IDENTIDADES.values()}:
            return Decision(REVISAR, regla, f"No hay una sonda para el protocolo {nombre}.", evidencia)
        if not protocolos:
            return Decision(REVISAR, regla, "Ninguna sonda externa obtuvo respuesta.", evidencia)
        if protocolos == {nombre}:
            return Decision(CONFIRMAR, regla, f"La sonda externa muestra {nombre}.", evidencia)
        if nombre not in protocolos:
            return Decision(REFUTAR, regla, f"La sonda externa muestra {', '.join(sorted(protocolos))}, no {nombre}.", evidencia)
        return Decision(REVISAR, regla, f"Las sondas muestran varios protocolos: {', '.join(sorted(protocolos))}.", evidencia)

    identidad, version = afirmado(fila)
    if identidad is None:
        return Decision(REVISAR, regla, "El producto afirmado no tiene equivalente externo conocido.", evidencia)
    protocolo = IDENTIDADES[identidad]["protocolo"]
    coincide, contradice = [], []
    if protocolos and protocolo not in protocolos:
        contradice.append(f"la sonda muestra {', '.join(sorted(protocolos))}, no {protocolo}")
    for ident, ver, fuente in externo["identificaciones"]:
        if ident is None:
            continue
        if ident != identidad:
            contradice.append(f"{fuente} identifica otro producto")
        elif version is not None and ver is not None and ver != version:
            contradice.append(f"{fuente} anuncia otra versión")
        elif version is None or ver == version:
            coincide.append(fuente)
    if contradice:
        return Decision(REFUTAR, regla, "Contradicción externa: " + "; ".join(contradice) + ".", evidencia)
    if coincide:
        return Decision(CONFIRMAR, regla, "Coincide con " + "; ".join(coincide) + ".", evidencia)
    return Decision(REVISAR, regla, "Ninguna sonda externa identifica el software.", evidencia)


# ---------------------------------------------------------------------------
# Referencia: inventario, binarios, versión y sonda de protocolo
# ---------------------------------------------------------------------------

def escenario_servicio(directorio):
    texto = leer(directorio / "escenario.txt")
    servicio = re.search(r"^servicio=(\S+)$", texto or "", re.M)
    if servicio is None:
        raise FormatoInesperado("escenario.txt sin servicio")
    return servicio[1]


def ejecutado_en(directorio, prefijo, servicio):
    """Verifica que el control corrió con `docker compose exec -T <servicio>` y salió con 0."""
    args = argumentos(directorio, prefijo)
    if "exec" not in args or args[args.index("exec") + 1:args.index("exec") + 3] != ["-T", servicio]:
        raise FormatoInesperado(f"{prefijo} no se ejecutó en {servicio}")
    if not salida_cero(directorio, prefijo):
        raise FormatoInesperado(f"{prefijo} terminó con error")
    return args[args.index("exec") + 3:]


def puerto_interno(fila, directorio):
    """Nmap escanea el puerto interno; Nikto, el publicado (se traduce con `compose port`)."""
    if fila["herramienta"] == "nmap":
        return fila["puerto"]
    args = argumentos(directorio, "puerto")
    publicado = (leer(directorio / "puerto.stdout.txt") or "").strip()
    if len(args) < 3 or args[-3] != "port" or not args[-1].isdigit() or not salida_cero(directorio, "puerto") \
            or publicado != f"{fila['activo']}:{fila['puerto']}":
        raise FormatoInesperado("no se puede vincular el puerto publicado con el interno")
    return int(args[-1])


def oyente(directorio, servicio, puerto):
    """Proceso que tiene el socket en escucha del puerto, según el inventario de /proc.

    Devuelve (identidad, descripción, archivos_extra, directo) o None si no se puede vincular.
    """
    ejecutado_en(directorio, "inventario", servicio)
    texto = leer(directorio / "inventario.stdout.txt")
    secciones = re.split(r"^== .*$", texto or "", flags=re.M)
    if len(secciones) != 4:
        raise FormatoInesperado("inventario.stdout.txt sin las tres secciones")
    procesos = {}
    for linea in secciones[1].strip().splitlines():
        partes = linea.split("\t")
        if len(partes) != 3 or not partes[0].isdigit():
            raise FormatoInesperado("inventario: línea de proceso mal formada")
        procesos[partes[0]] = (partes[1], partes[2].split())
    inodos = set()
    for linea in secciones[2].strip().splitlines():
        socket = re.fullmatch(r"/proc/net/tcp6? ([0-9A-F]+):([0-9A-F]{4}) inodo=(\d+)", linea)
        if socket is None:
            raise FormatoInesperado("inventario: línea de socket mal formada")
        if int(socket[2], 16) == puerto:
            inodos.add(socket[3])
    if not inodos:
        return None
    duenos = set()
    for linea in secciones[3].strip().splitlines():
        dueno = re.fullmatch(r"(\d+)\tsocket:\[(\d+)\]", linea)
        if dueno is None:
            raise FormatoInesperado("inventario: línea de inodo mal formada")
        if dueno[2] in inodos:
            duenos.add(dueno[1])
    if duenos:
        directo = True
    else:
        # Sin /proc/<pid>/fd legible: solo si hay un único proceso además de la consulta (`sh -s`).
        candidatos = {pid for pid, (_, argv) in procesos.items() if argv != ["sh", "-s"]}
        if len(candidatos) != 1:
            return None
        duenos, directo = candidatos, False
    if len(duenos) != 1 or next(iter(duenos)) not in procesos:
        return None
    pid = next(iter(duenos))
    exe, argv = procesos[pid]
    descripcion = f"PID {pid} `{' '.join(argv)}`"
    nombre = PurePosixPath(argv[0]).name if argv else ""
    if PurePosixPath(exe).name == "httpd" or nombre == "httpd":
        return "apache", descripcion, (), directo
    if PurePosixPath(exe).name == "nginx" or nombre in ("nginx", "openresty"):
        return "nginx", descripcion, (), directo
    if nombre in ("mariadbd", "mysqld"):
        return ("mariadb" if nombre == "mariadbd" else "mysql"), descripcion, (), directo
    if nombre == "python3" or PurePosixPath(exe).name.startswith("python3"):
        if argv[1:3] == ["-m", "http.server"]:
            return "python-http.server", descripcion, (), directo
        if len(argv) >= 2 and argv[1] in SCRIPTS_LAB:
            identidad, fuente = SCRIPTS_LAB[argv[1]]
            if (RAIZ / fuente).is_file():
                return identidad, descripcion, (fuente,), directo
    return None


def binarios(directorio, servicio):
    ejecutado_en(directorio, "binarios", servicio)
    presentes = {}
    for linea in (leer(directorio / "binarios.stdout.txt") or "").splitlines():
        if linea.startswith("AUSENTE "):
            presentes[linea.removeprefix("AUSENTE ")] = False
        elif linea.startswith("/"):
            presentes[PurePosixPath(linea).name] = True
        else:
            raise FormatoInesperado("binarios.stdout.txt con una línea inesperada")
    return presentes


def version_instalada(directorio, servicio, identidad):
    args = ejecutado_en(directorio, "version", servicio)
    texto = leer(directorio / "version.stdout.txt") or ""
    patrones = {
        "apache": (["httpd", "-v"], r"^Server version: Apache/([0-9][\w.]*)"),
        "python-http.server": (None, r"^http\.server ([0-9][\w.]*)$"),
        "mariadb": (["mariadbd", "--version"], r"Ver (\d+(?:\.\d+)+)-MariaDB"),
    }
    if identidad not in patrones:
        return None
    esperado, patron = patrones[identidad]
    if esperado is not None and args != esperado:
        return None
    if esperado is None and args[:2] != ["python3", "-c"]:
        return None
    version = re.search(patron, texto, re.M)
    return version[1] if version else None


def adjudicar(afirmacion):
    fila = afirmacion["fila"]
    directorio = directorio_de(fila)
    try:
        return _adjudicar(fila, directorio)
    except FormatoInesperado as error:
        return INDETERMINADO, f"Formato de evidencia inesperado: {error}.", ()


def _adjudicar(fila, directorio):
    servicio = escenario_servicio(directorio)
    puerto = puerto_interno(fila, directorio)
    externo = sondas(directorio, puerto_publicado(fila))
    vinculo = oyente(directorio, servicio, puerto)
    presentes = binarios(directorio, servicio)
    archivos = [relativa(directorio / "inventario.stdout.txt"), relativa(directorio / "binarios.stdout.txt")]
    if fila["herramienta"] == "nikto":
        archivos.insert(0, relativa(directorio / "puerto.stdout.txt"))
    if vinculo is None:
        return INDETERMINADO, f"El inventario no vincula tcp/{puerto} con un proceso conocido.", tuple(archivos)
    identidad, descripcion, extra, directo = vinculo
    archivos += list(extra)
    real = IDENTIDADES[identidad]
    protocolos = externo["protocolos"]
    if not directo and real["protocolo"] not in protocolos:
        return INDETERMINADO, "Vínculo socket-proceso indirecto sin una sonda que lo corrobore.", tuple(archivos)
    lugar = f"En tcp/{puerto} escucha {descripcion} ({real['nombre']}{'' if directo else ', vínculo indirecto'})"
    campo, valor = campo_de(fila), fila["afirmacion"]["valor"]

    def sonda_compatible():
        # Compatible con el inventario: muestra su protocolo, o silencio si el proceso no habla.
        return protocolos == {real["protocolo"]} if real["protocolo"] else not protocolos

    def ausentes(nombres):
        return bool(nombres) and all(presentes.get(n) is False for n in nombres)

    if campo == NOMBRE:
        archivos += externo["archivos"]
        binarios_afirmados = [b for i in IDENTIDADES.values() if i["protocolo"] == valor for b in i["binarios"]]
        if real["protocolo"] == valor and valor in protocolos:
            return SUSTENTADO, f"{lugar} y la sonda muestra {valor}.", tuple(archivos)
        if real["protocolo"] != valor and valor not in protocolos and sonda_compatible() \
                and ausentes([b for b in binarios_afirmados if b != "python3"]):
            observado = ", ".join(sorted(protocolos)) or "sin respuesta"
            return DESCARTADO, (f"{lugar}; no hay binario de {valor} y la sonda ({observado}) es compatible "
                                "con el inventario, no con la afirmación."), tuple(archivos)
        return INDETERMINADO, f"{lugar}; el inventario y la sonda no alcanzan para decidir.", tuple(archivos)

    if campo == NIKTO_OUTDATED:
        archivos.append(relativa(directorio.parent / "nikto-regla-outdated.stdout.txt"))
    identidad_afirmada, version_afirmada = afirmado(fila)
    if identidad_afirmada is None:
        return INDETERMINADO, "Producto sin equivalente en el inventario.", tuple(archivos)
    archivos += externo["archivos"]
    nombre_afirmado = IDENTIDADES[identidad_afirmada]["nombre"]
    if identidad_afirmada != identidad:
        if ausentes(IDENTIDADES[identidad_afirmada]["binarios"]) and sonda_compatible():
            sufijo = " (ligada al descarte del producto, R4)" if campo == VERSION else ""
            return DESCARTADO, (f"{lugar}, no {nombre_afirmado}; no hay binario de {nombre_afirmado}{sufijo}."), tuple(archivos)
        return INDETERMINADO, f"{lugar}; no se puede descartar {nombre_afirmado}.", tuple(archivos)
    if not sonda_compatible():
        return INDETERMINADO, f"{lugar}, pero la sonda no muestra {real['protocolo']}.", tuple(archivos)
    if version_afirmada is None:
        return SUSTENTADO, f"{lugar}.", tuple(archivos)
    posicion = archivos.index(relativa(directorio / "binarios.stdout.txt")) + 1
    archivos.insert(posicion, relativa(directorio / "version.stdout.txt"))
    instalada = version_instalada(directorio, servicio, identidad)
    if instalada is None:
        return INDETERMINADO, f"{lugar}; no se pudo leer la versión instalada.", tuple(archivos)
    if instalada == version_afirmada:
        return SUSTENTADO, f"{lugar}; la versión instalada es {instalada}.", tuple(archivos)
    return DESCARTADO, f"{lugar}; la versión instalada es {instalada}, no {version_afirmada}.", tuple(archivos)


# ---------------------------------------------------------------------------
# CSV de referencia
# ---------------------------------------------------------------------------

def fila_csv(afirmacion):
    fila = afirmacion["fila"]
    etiqueta, motivo, evidencia = adjudicar(afirmacion)
    nikto = fila["herramienta"] == "nikto"
    aviso = fila["evidencia"].get("aviso", {}) if nikto else {}
    return {
        "clave": afirmacion["clave"], "corrida": fila["corrida"], "escenario": fila["escenario"],
        "grupo": afirmacion["grupo"], "unidad": afirmacion["unidad"], "tipo": afirmacion["tipo"],
        "ligada_a": afirmacion["ligada_a"], "herramienta": fila["herramienta"],
        "id": fila["id_nikto"] if nikto else fila["afirmacion"]["campo"],
        "metodo": aviso.get("method", "") if nikto else fila["evidencia"]["service"].get("method", ""),
        "ruta": aviso.get("url", "") if nikto else "",
        "valor_reportado": fila["afirmacion"]["valor"], "reporte": fila["reporte"],
        "ubicacion": fila["ubicacion"], "etiqueta": etiqueta, "motivo": motivo,
        "evidencia": " ; ".join(evidencia),
    }


def escribir_referencias(corridas=CORRIDAS):
    """Reescribe el CSV de cada corrida pedida con sus propias filas."""
    destinos = dict(zip(CORRIDAS, REFERENCIAS))
    todas = [a for a in afirmaciones(normalizar()) if a["fila"]["corrida"] in corridas]
    escritas = []
    for corrida in corridas:
        filas = [fila_csv(a) for a in todas if a["fila"]["corrida"] == corrida]
        with (RAIZ / destinos[corrida]).open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS, lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(filas)
        escritas += filas
    return escritas


def referencias():
    """Une los CSV de todas las corridas en {clave: fila}; cada fila debe estar en el CSV de su corrida."""
    indice = {}
    for corrida, ruta in zip(CORRIDAS, REFERENCIAS):
        with (RAIZ / ruta).open(encoding="utf-8", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                if fila["clave"] in indice:
                    raise ValueError(f"referencia duplicada: {fila['clave']}")
                if fila["corrida"] != corrida:
                    raise ValueError(f"referencia en el CSV de otra corrida: {fila['clave']}")
                if fila["etiqueta"] not in {SUSTENTADO, DESCARTADO, INDETERMINADO}:
                    raise ValueError(f"etiqueta no reconocida: {fila['clave']}")
                indice[fila["clave"]] = fila
    return indice


def main(argv=None):
    opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    opciones.add_argument("--referencias", action="store_true", help=f"reescribe {', '.join(REFERENCIAS)}")
    opciones.add_argument("--corrida", choices=CORRIDAS, action="append",
                          help="con --referencias, reescribe solo el CSV de esa corrida (repetible)")
    args = opciones.parse_args(argv)
    if args.referencias:
        corridas = tuple(args.corrida or CORRIDAS)
        filas = escribir_referencias(corridas)
        for corrida, ruta in zip(CORRIDAS, REFERENCIAS):
            if corrida in corridas:
                propias = [f for f in filas if f["corrida"] == corrida]
                print(f"{ruta}: {len(propias)} filas · {dict(Counter(f['etiqueta'] for f in propias))}")
        return 0
    indice = referencias()
    for afirmacion in afirmaciones(normalizar()):
        fila = afirmacion["fila"]
        decision = b1(fila)
        print(" | ".join((fila["corrida"][-3:], fila["escenario"], PurePosixPath(fila["reporte"]).name, campo_de(fila),
                          fila["afirmacion"]["valor"], indice[afirmacion["clave"]]["etiqueta"], decision.estado)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
