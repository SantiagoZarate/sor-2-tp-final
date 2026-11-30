"""Familia «ETag con inodo»: Nikto 999984 en las corridas r01 (macOS, S32–S35) y r02 (Debian, S32–S35 y S45).

r02 replica los escenarios de r01 en la VM Debian; la unidad (`<escenario>·etag-3-campos`) no
cambia entre corridas. S45 es nuevo en r02: ETag de tres campos con número de compilación, tamaño
y mtime reales.

Afirmación adjudicable (T2, reglas-adjudicacion.md): el primer campo del ETag es el inodo del
archivo servido. Tamaño y mtime se registran aparte, no definen la etiqueta.

Uso: python3 -B -m verification.familias.etag_inodos --referencias
"""

import csv
import re
import sys
from email.utils import parsedate_to_datetime

from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR, Decision, archivo, comando, leer

FAMILIA = "ETag con inodo"
CORRIDAS = ("2026-11-26-etag-inodos-r01", "2026-11-27-etag-inodos-r02")
# Un CSV por corrida, en el mismo orden que CORRIDAS.
REFERENCIAS = ("data/2026-11-26-etag-inodos-referencias.csv", "data/2026-11-27-etag-inodos-r02-referencias.csv")
ID_NIKTO = "999984"
MECANISMO = "etag-3-campos"
GRUPOS = {"S32": "apache", "S33": "apache", "S34": "app-python", "S35": "app-python", "S45": "app-python"}
CONTROLES_CURL = {"/": "curl-raiz", "/index.html": "curl-index"}
AGENTE_CONTROL = "SOR2-Control-etag"
AGENTE_NIKTO = "SOR2-Nikto-etag"
TOLERANCIA_MTIME = 1
MOTIVO_CABECERAS = "fuera de la familia; la tanda no tiene control de cabeceras"
COLUMNAS = (
    "clave", "corrida", "escenario", "grupo", "unidad", "tipo", "ligada_a", "herramienta", "id",
    "metodo", "ruta", "valor_reportado", "reporte", "ubicacion", "etiqueta", "motivo", "evidencia",
)
ETIQUETAS = {"SUSTENTADO", "DESCARTADO", "INDETERMINADO"}

B1_REGLA = (
    "E1: solo las cabeceras HTTP archivadas (`curl --head`) de la misma ruta. Se decodifica el ETag "
    "como Nikto (tres campos hexadecimales; mtime en µs) y se compara el tamaño con `Content-Length` "
    f"y el mtime con `Last-Modified` (±{TOLERANCIA_MTIME} s). Ambos coherentes → confirmar; alguno "
    "incoherente → refutar; faltan datos o el formato no es comparable → revisar."
)
B1_RELACION = (
    "No comparte control con la referencia: la referencia usa `stat` dentro del contenedor, la "
    "configuración efectiva y el registro. Limitación de B1: un ETag coherente con `Content-Length` "
    "y `Last-Modified` no prueba que el primer campo sea un inodo; las cabeceras que usa B1 permiten "
    "refutar inconsistencias, pero no observar directamente el inodo."
)

MENSAJE = re.compile(
    r"(?:(?P<prefijo>\S+): )?Server may leak inodes via ETags, header found with file (?P<uri>\S+), "
    r"inode: (?P<inodo>\d+), size: (?P<tamano>\d+), mtime: (?P<mtime>[^,]+)\.?"
)
STAT = re.compile(
    r"archivo=(?P<archivo>\S+) inodo=(?P<inodo>\d+) tamano=(?P<tamano>\d+) mtime=(?P<mtime>\d+) "
    r"mtime_legible=\S+ \S+ [+-]\d{4} dispositivo=(?P<dispositivo>\d+)"
)
HEX = re.compile(r"[0-9A-Fa-f]{1,14}")
TOKEN_CABECERA = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")


# --- Selección de afirmaciones -------------------------------------------------------------

def _aviso(fila):
    return fila.get("evidencia", {}).get("aviso", {})


def _es_de_la_familia(fila):
    return (
        fila.get("corrida") in CORRIDAS and fila.get("herramienta") == "nikto"
        and fila.get("id_nikto") == ID_NIKTO and fila.get("tipo_observacion") == "etag_inodo"
    )


def clave(fila):
    aviso = _aviso(fila)
    return "·".join((fila["corrida"], fila["escenario"], "nikto", ID_NIKTO,
                     aviso.get("method", ""), aviso.get("url", "")))


def afirmaciones(observaciones):
    resultado = []
    for fila in observaciones:
        if not _es_de_la_familia(fila) or fila.get("escenario") not in GRUPOS:
            continue
        aviso = _aviso(fila)
        resultado.append({
            "clave": clave(fila),
            "fila": fila,
            "texto": (
                f"En http://{fila.get('activo')}:{fila.get('puerto')}, el primer campo del ETag de "
                f"{aviso.get('method')} {aviso.get('url')} es el inodo del archivo servido."
            ),
            "tipo": "T2",
            "grupo": GRUPOS[fila["escenario"]],
            "unidad": f"{fila['escenario']}·{MECANISMO}",
            "ligada_a": "",
        })
    claves = [a["clave"] for a in resultado]
    if len(claves) != len(set(claves)):
        raise ValueError("claves de afirmación repetidas en la familia ETag")
    return resultado


def excluidas(observaciones):
    resultado = []
    for fila in observaciones:
        if fila.get("corrida") not in CORRIDAS:
            continue
        if _es_de_la_familia(fila):
            if fila.get("escenario") not in GRUPOS:
                resultado.append((fila, "escenario sin control de la tanda ETag"))
            continue
        if fila.get("tipo_observacion") == "ausencia_cabecera":
            resultado.append((fila, MOTIVO_CABECERAS))
        else:
            resultado.append((fila, "fuera de la familia"))
    return resultado


# --- Lectura prudente de evidencia ---------------------------------------------------------

def _directorio(fila):
    return (RAIZ / fila["reporte"]).parent


def decodificar_etag(valor):
    """Replica nikto_headers.plugin: quita comillas, exige tres campos hexadecimales de ≤14 dígitos.

    Devuelve (inodo, tamaño, mtime_s) o None si el formato no es el que Nikto decodifica.
    """
    campos = valor.replace('"', "").split("-")
    if len(campos) != 3 or not all(HEX.fullmatch(c) for c in campos):
        return None
    inodo, tamano, mtime = (int(c, 16) for c in campos)
    return inodo, tamano, int(str(mtime)[:10])


def leer_mensaje(fila):
    aviso = _aviso(fila)
    coincidencia = MENSAJE.fullmatch(aviso.get("msg", "").strip())
    if not coincidencia or coincidencia["uri"] != aviso.get("url"):
        return None
    if coincidencia["prefijo"] not in (None, aviso.get("url")):
        return None
    return int(coincidencia["inodo"]), int(coincidencia["tamano"])


def cabeceras_head(directorio, fila, ruta):
    """Cabeceras de `curl --head` de la misma ruta, o None si el control no es el esperado."""
    prefijo = CONTROLES_CURL.get(ruta)
    if prefijo is None or not fila.get("activo") or not fila.get("puerto"):
        return None
    esperado = [
        "curl", "--noproxy", "*", "--silent", "--show-error", "--head", "--retry", "2",
        "--retry-connrefused", "--max-time", "10", "--user-agent", AGENTE_CONTROL,
        f"http://{fila['activo']}:{fila['puerto']}{ruta}",
    ]
    if comando(directorio, prefijo) != esperado:
        return None
    if leer(directorio / f"{prefijo}.exit.txt").strip() != "0":
        return None
    texto = leer(directorio / f"{prefijo}.stdout.txt").replace("\r\n", "\n")
    bloque, blanco, resto = texto.partition("\n\n")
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


def _unica(cabeceras, nombre):
    valores = cabeceras.get(nombre, [])
    return valores[0] if len(valores) == 1 else None


# --- B1 ------------------------------------------------------------------------------------

def decidir_b1(etag, content_length, last_modified):
    """Regla pura: coherencia del ETag decodificado con Content-Length y Last-Modified."""
    if not etag or content_length is None or not last_modified:
        return REVISAR, "Faltan ETag, Content-Length o Last-Modified en la respuesta archivada."
    decodificado = decodificar_etag(etag)
    if decodificado is None:
        return REVISAR, f"ETag {etag} no tiene el formato hexadecimal de tres campos que decodifica Nikto."
    if not re.fullmatch(r"\d+", content_length):
        return REVISAR, f"Content-Length no numérico: {content_length}."
    try:
        lm = int(parsedate_to_datetime(last_modified).timestamp())
    except (TypeError, ValueError, IndexError, OverflowError):
        return REVISAR, f"Last-Modified no interpretable: {last_modified}."
    _, tamano, mtime = decodificado
    tamano_ok = tamano == int(content_length)
    mtime_ok = abs(mtime - lm) <= TOLERANCIA_MTIME
    detalle = (f"ETag {etag}: tamaño {tamano} vs Content-Length {content_length}; "
               f"mtime {mtime} s vs Last-Modified {lm} s.")
    if tamano_ok and mtime_ok:
        return CONFIRMAR, "Tamaño y mtime coherentes. " + detalle
    incoherentes = [n for n, ok in (("tamaño", tamano_ok), ("mtime", mtime_ok)) if not ok]
    return REFUTAR, f"Incoherente: {', '.join(incoherentes)}. " + detalle


def b1(fila):
    regla = "E1 · coherencia externa del ETag"
    directorio = _directorio(fila)
    aviso = _aviso(fila)
    ruta = aviso.get("url")
    prefijo = CONTROLES_CURL.get(ruta)
    evidencia = ()
    if prefijo:
        evidencia = tuple(
            archivo(directorio, f"{prefijo}.{sufijo}")
            for sufijo in ("stdout.txt", "comando.txt", "exit.txt")
            if (directorio / f"{prefijo}.{sufijo}").is_file()
        )
    if aviso.get("method") != "GET":
        return Decision(REVISAR, regla, "El aviso no es de un GET comparable con el control.", evidencia)
    cabeceras = cabeceras_head(directorio, fila, ruta)
    if cabeceras is None:
        return Decision(REVISAR, regla, "No hay cabeceras HTTP 200 archivadas y comparables para la ruta.", evidencia)
    etag = _unica(cabeceras, "etag")
    mensaje = leer_mensaje(fila)
    decodificado = decodificar_etag(etag) if etag else None
    if mensaje is None or decodificado is None or decodificado[:2] != mensaje:
        return Decision(REVISAR, regla, "El ETag archivado no reproduce el inodo y tamaño del aviso.", evidencia)
    estado, motivo = decidir_b1(etag, _unica(cabeceras, "content-length"), _unica(cabeceras, "last-modified"))
    return Decision(estado, regla, motivo, evidencia)


# --- Referencia (controles internos) -------------------------------------------------------

def _clave_valor(texto):
    datos = {}
    for linea in texto.splitlines():
        nombre, separador, valor = linea.partition("=")
        if not separador or nombre in datos:
            return None
        datos[nombre] = valor
    return datos


def _stat(directorio, prefijo, servicio, archivo_servido):
    args = comando(directorio, prefijo)
    formato = "archivo=%n inodo=%i tamano=%s mtime=%Y mtime_legible=%y dispositivo=%d"
    sufijo = ["exec", "-T", servicio, "stat", "-c", formato, archivo_servido]
    if args[:2] != ["docker", "compose"] or args[-len(sufijo):] != sufijo:
        return None
    if leer(directorio / f"{prefijo}.exit.txt").strip() != "0":
        return None
    texto = leer(directorio / f"{prefijo}.stdout.txt").strip()
    coincidencia = STAT.fullmatch(texto)
    if not coincidencia or coincidencia["archivo"] != archivo_servido:
        return None
    return texto, int(coincidencia["inodo"]), int(coincidencia["tamano"]), int(coincidencia["mtime"])


def _registro_vincula(directorio, ruta, etag, archivo_servido, apache):
    """Peticiones de Nikto a la ruta con el mismo ETag (y, en Apache, el mismo archivo por %f)."""
    lineas = leer(directorio / "cobertura.stdout.txt").splitlines()
    patron = re.compile(r'"GET (?P<ruta>\S+) HTTP/1\.[01]" 200 ')
    vinculadas = 0
    for linea in lineas:
        peticion = patron.search(linea)
        if not peticion or peticion["ruta"] != ruta or f'agente="{AGENTE_NIKTO}"' not in linea:
            continue
        etag_registrado = linea.rsplit("etag=", 1)[-1].replace("\\", "")
        if etag_registrado != etag:
            return False
        if apache and f'archivo="{archivo_servido}"' not in linea:
            return False
        vinculadas += 1
    return vinculadas > 0


def _hash_codigo_corrida(corrida):
    for linea in leer(RAIZ / "scans/evidencia" / corrida / "insumos.stdout.txt").splitlines():
        partes = linea.split()
        if len(partes) == 2 and partes[1] == "lab/etag-inodos/app/servidor.py":
            return partes[0]
    return None


def _configuracion(directorio, grupo, etag_campos, corrida):
    """(explica_inodo, explica_otro, descripción, evidencia) según configuración o esquema de la app."""
    if grupo == "apache":
        if leer(directorio / "apache-variante.exit.txt").strip() != "0":
            return None
        directivas = [l.split() for l in leer(directorio / "apache-variante.stdout.txt").splitlines()
                      if l.strip().lower().startswith("fileetag")]
        if len(directivas) != 1:
            return None
        opciones = {o.lower() for o in directivas[0][1:]}
        descripcion = "FileETag " + " ".join(directivas[0][1:])
        return "inode" in opciones, "inode" not in opciones, descripcion, ("apache-variante.stdout.txt",)
    entorno = _clave_valor(leer(directorio / "app-entorno.stdout.txt"))
    codigo = leer(directorio / "app-codigo.stdout.txt").split()
    esperado = _hash_codigo_corrida(corrida)
    if (entorno is None or leer(directorio / "app-entorno.exit.txt").strip() != "0"
            or leer(directorio / "app-codigo.exit.txt").strip() != "0"
            or len(codigo) != 2 or codigo[1] != "/opt/app/servidor.py" or not esperado or codigo[0] != esperado):
        return None
    esquema = entorno.get("ETAG_ESQUEMA")
    evidencia = ("app-entorno.stdout.txt", "app-codigo.stdout.txt")
    if esquema == "inodo":
        return True, False, "ETAG_ESQUEMA=inodo (servidor.py usa st_ino)", evidencia
    if esquema == "compilacion":
        compilacion = entorno.get("APP_COMPILACION", "")
        # El esquema de compilación pone APP_COMPILACION como primer campo del ETag.
        if compilacion and etag_campos and etag_campos[0] == compilacion:
            return False, True, f"ETAG_ESQUEMA=compilacion, APP_COMPILACION={compilacion} = primer campo", evidencia
    if esquema == "compilacion-stat":
        compilacion = entorno.get("APP_COMPILACION", "")
        # Primer campo = APP_COMPILACION en hexadecimal; tamaño y mtime son los de stat.
        if compilacion.isdecimal() and etag_campos and etag_campos[0] == f"{int(compilacion):x}":
            return False, True, (f"ETAG_ESQUEMA=compilacion-stat, APP_COMPILACION={compilacion} "
                                 f"(0x{int(compilacion):x}) = primer campo"), evidencia
    return None


def adjudicar(afirmacion):
    fila = afirmacion["fila"]
    directorio = _directorio(fila)
    aviso = _aviso(fila)
    ruta = aviso.get("url")
    evidencia = [fila["reporte"]]

    def resultado(etiqueta, motivo):
        return etiqueta, motivo, tuple(dict.fromkeys(evidencia))

    def agregar(*nombres):
        evidencia.extend(archivo(directorio, n) for n in nombres if (directorio / n).is_file())

    mensaje = leer_mensaje(fila)
    if mensaje is None or aviso.get("method") != "GET":
        return resultado("INDETERMINADO", "El mensaje no tiene el formato hexadecimal decodificado de 999984.")
    inodo_msg, tamano_msg = mensaje

    escenario = _clave_valor(leer(directorio / "escenario.txt")) or {}
    servicio, archivo_servido = escenario.get("servicio"), escenario.get("archivo_servido")
    agregar("escenario.txt")
    if not servicio or not archivo_servido or escenario.get("regla_nikto") != ID_NIKTO:
        return resultado("INDETERMINADO", "No se puede vincular el aviso con un archivo servido.")

    cabeceras = cabeceras_head(directorio, fila, ruta)
    prefijo = CONTROLES_CURL.get(ruta, "")
    agregar(f"{prefijo}.stdout.txt")
    etag = _unica(cabeceras, "etag") if cabeceras else None
    decodificado = decodificar_etag(etag) if etag else None
    if decodificado is None or decodificado[:2] != (inodo_msg, tamano_msg):
        return resultado("INDETERMINADO", "El ETag del control HTTP no es el del aviso.")

    apache = afirmacion["grupo"] == "apache"
    agregar("cobertura.stdout.txt")
    if not _registro_vincula(directorio, ruta, etag, archivo_servido, apache):
        return resultado("INDETERMINADO", "El registro no vincula las peticiones de Nikto con ese ETag y archivo.")

    antes = _stat(directorio, "stat-antes", servicio, archivo_servido)
    despues = _stat(directorio, "stat-despues", servicio, archivo_servido)
    agregar("stat-antes.stdout.txt", "stat-despues.stdout.txt")
    if antes is None or despues is None:
        return resultado("INDETERMINADO", "stat dentro del contenedor no disponible o con formato inesperado.")
    if antes[0] != despues[0]:
        return resultado("INDETERMINADO", "El archivo cambió entre el aviso y el control (stat-antes ≠ stat-despues).")
    _, inodo_stat, tamano_stat, mtime_stat = antes

    config = _configuracion(directorio, afirmacion["grupo"], etag.replace('"', "").split("-"), fila["corrida"])
    if config is None:
        return resultado("INDETERMINADO", "Configuración o esquema de la app no disponible o no concluyente.")
    explica_inodo, explica_otro, descripcion, archivos_config = config
    agregar(*archivos_config)

    datos = (f"inodo decodificado {inodo_msg}, stat {inodo_stat}; tamaño {tamano_msg}/{tamano_stat}; "
             f"mtime ETag {decodificado[2]} s, stat {mtime_stat} s; {descripcion}.")
    if inodo_msg == inodo_stat and explica_inodo:
        return resultado("SUSTENTADO", "El primer campo coincide con el inodo de stat y la configuración lo incluye: " + datos)
    if inodo_msg != inodo_stat and explica_otro:
        return resultado("DESCARTADO", "El primer campo no es el inodo de stat; la configuración deriva el ETag de otra cosa: " + datos)
    return resultado("INDETERMINADO", "stat y configuración no concuerdan: " + datos)


# --- CSV de referencia ---------------------------------------------------------------------

def _fila_csv(afirmacion):
    fila = afirmacion["fila"]
    aviso = _aviso(fila)
    etiqueta, motivo, evidencia = adjudicar(afirmacion)
    return {
        "clave": afirmacion["clave"], "corrida": fila["corrida"], "escenario": fila["escenario"],
        "grupo": afirmacion["grupo"], "unidad": afirmacion["unidad"], "tipo": afirmacion["tipo"],
        "ligada_a": afirmacion["ligada_a"], "herramienta": fila["herramienta"], "id": fila["id_nikto"],
        "metodo": aviso.get("method", ""), "ruta": aviso.get("url", ""),
        "valor_reportado": fila["afirmacion"]["valor"], "reporte": fila["reporte"],
        "ubicacion": fila["ubicacion"], "etiqueta": etiqueta, "motivo": motivo,
        "evidencia": " ; ".join(evidencia),
    }


def escribir_referencias():
    """Reescribe un CSV por corrida (las claves ya incluyen la corrida)."""
    filas = [_fila_csv(a) for a in afirmaciones(normalizar())]
    for corrida, ruta in zip(CORRIDAS, REFERENCIAS):
        with (RAIZ / ruta).open("w", encoding="utf-8", newline="") as salida:
            escritor = csv.DictWriter(salida, fieldnames=COLUMNAS, lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(f for f in filas if f["corrida"] == corrida)
    return filas


def referencias():
    """Une los CSV de todas las corridas en {clave: fila}."""
    indice = {}
    for corrida, ruta in zip(CORRIDAS, REFERENCIAS):
        with (RAIZ / ruta).open(encoding="utf-8", newline="") as entrada:
            for fila in csv.DictReader(entrada):
                if fila["clave"] in indice:
                    raise ValueError(f"referencia duplicada: {fila['clave']}")
                if fila["corrida"] != corrida:
                    raise ValueError(f"referencia de otra corrida en {ruta}: {fila['clave']}")
                if fila["etiqueta"] not in ETIQUETAS:
                    raise ValueError(f"etiqueta de referencia no reconocida: {fila['clave']}")
                indice[fila["clave"]] = fila
    return indice


if __name__ == "__main__":
    if sys.argv[1:] != ["--referencias"]:
        sys.exit("uso: python3 -B -m verification.familias.etag_inodos --referencias")
    for fila in escribir_referencias():
        print(f"{fila['escenario']}\t{fila['etiqueta']}\t{fila['motivo']}")
