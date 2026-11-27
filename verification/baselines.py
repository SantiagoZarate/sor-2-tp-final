"""Reglas de B1 sobre controles ya archivados. No consultan etiquetas ni ejecutan comandos."""

import re
import shlex
from dataclasses import dataclass

from parser.normalizar import RAIZ

CONFIRMAR = "CONFIRMAR"
REFUTAR = "REFUTAR"
REVISAR = "REVISAR"
TOKEN_CABECERA = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")


@dataclass(frozen=True)
class Decision:
    estado: str
    regla: str
    motivo: str
    evidencia: tuple = ()


def archivo(directorio, nombre):
    return (directorio / nombre).relative_to(RAIZ).as_posix()


def leer(path):
    try:
        return path.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeError):
        return ""


def comando(directorio, prefijo):
    registro = leer(directorio / f"{prefijo}.comando.txt")
    linea = next((l.removeprefix("comando: ") for l in registro.splitlines() if l.startswith("comando: ")), "")
    try:
        return shlex.split(linea)
    except ValueError:
        return []


def respuesta_http(directorio, observacion, metodo, ruta):
    """Acepta solo el formato de los GET simples de esta tanda, no cualquier comando curl."""
    if metodo != "GET" or not ruta or not observacion.get("activo") or not observacion.get("puerto"):
        return None
    esperado = f"http://{observacion['activo']}:{observacion['puerto']}{ruta}"
    args = comando(directorio, "curl")
    patron = [
        "curl", "--noproxy", "*", "--fail", "--silent", "--show-error",
        "--max-time", "10", "--dump-header", "-", "--output",
    ]
    # Las corridas de proxy añadieron opciones de reintento, no cambiaron la solicitud.
    for opciones in ([], ["--retry", "3", "--retry-connrefused"], ["--retry", "3", "--retry-all-errors"]):
        prefijo = patron[:6] + opciones + patron[6:]
        if len(args) == len(prefijo) + 2 and args[:-2] == prefijo and args[-1] == esperado:
            break
    else:
        return None
    if leer(directorio / "curl.exit.txt").strip() != "0":
        return None
    stdout = leer(directorio / "curl.stdout.txt")
    bloque, blanco, resto = stdout.partition("\n\n")
    lineas = bloque.splitlines()
    if not blanco or resto.strip() or not lineas or not re.fullmatch(r"HTTP/1\.[01] 200(?: .*)?", lineas[0]):
        return None
    cabeceras = {}
    for linea in lineas[1:]:
        nombre, separador, valor = linea.partition(":")
        if not separador or not TOKEN_CABECERA.fullmatch(nombre):
            return None
        cabeceras.setdefault(nombre.lower(), []).append(valor.strip())
    return cabeceras


def decidir_cabecera(cabecera, respuesta):
    if respuesta is None:
        return REVISAR, "No hay un control HTTP 200 comparable."
    if cabecera in respuesta:
        return REFUTAR, f"{cabecera} está presente en el GET comparable."
    return CONFIRMAR, f"{cabecera} no aparece en el GET comparable."


def b1_cabecera(observacion):
    directorio = (RAIZ / observacion["reporte"]).parent
    aviso = observacion["evidencia"]["aviso"]
    respuesta = respuesta_http(directorio, observacion, aviso.get("method"), aviso.get("url"))
    estado, motivo = decidir_cabecera(observacion["cabecera"], respuesta)
    enlaces = ("curl.stdout.txt", "curl.comando.txt", "curl.exit.txt")
    evidencia = tuple(archivo(directorio, nombre) for nombre in enlaces if (directorio / nombre).is_file())
    return Decision(estado, "H1 · cabecera en respuesta comparable", motivo, evidencia)


def decidir_identidad(reportado, observado):
    if observado is None:
        return REVISAR, "No hay una identificación de inventario vinculada al puerto."
    if reportado == observado:
        return CONFIRMAR, f"El inventario del servicio publicado coincide: {observado}."
    return REFUTAR, f"El inventario del servicio publicado indica {observado}, no {reportado}."


def b1_identificacion(observacion):
    directorio = (RAIZ / observacion["reporte"]).parent
    esperado = f"{observacion.get('activo')}:{observacion.get('puerto')}"
    inventario = re.fullmatch(r"nginx version: (nginx)/([0-9.]+)", leer(directorio / "nginx-version.stderr.txt").strip())
    puerto = comando(directorio, "puerto")
    version = comando(directorio, "nginx-version")
    vinculado = (
        len(puerto) == 7 and len(version) == 9
        and puerto[:3] == version[:3] == ["docker", "compose", "-f"]
        and puerto[3] == version[3]
        and puerto[4:] == ["port", version[6], "80"]
        and version[4:6] == ["exec", "-T"] and version[7:] == ["nginx", "-v"]
        and leer(directorio / "puerto.exit.txt").strip() == "0"
        and leer(directorio / "nginx-version.exit.txt").strip() == "0"
        and leer(directorio / "puerto.stdout.txt").strip() == esperado
    )
    campo = observacion["afirmacion"]["campo"]
    observado = inventario[1 if campo == "service/@product" else 2] if inventario and vinculado else None
    estado, motivo = decidir_identidad(observacion["afirmacion"]["valor"], observado)
    enlaces = ("puerto.stdout.txt", "nginx-version.stderr.txt")
    evidencia = tuple(archivo(directorio, nombre) for nombre in enlaces if (directorio / nombre).is_file())
    return Decision(estado, "I1 · inventario vinculado al puerto", motivo, evidencia)


def b1_frontal_externo(observacion):
    directorio = (RAIZ / observacion["reporte"]).parent
    respuesta = respuesta_http(directorio, observacion, "GET", "/")
    servidor = ", ".join(respuesta.get("server", [])) if respuesta else ""
    if servidor:
        motivo = f"Server: {servidor} es compatible con un backend; no identifica el proceso del frontal."
    else:
        motivo = "Sin evidencia externa que identifique el proceso que recibe la conexión."
    evidencia = (archivo(directorio, "curl.stdout.txt"),) if respuesta is not None else ()
    return Decision(REVISAR, "P1 · huella externa no prueba el frontal", motivo, evidencia)
