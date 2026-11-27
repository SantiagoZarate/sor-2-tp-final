"""Familia «Métodos HTTP» (S28–S31; S47–S48 reservados): afirmaciones, B1 externa y referencia con controles internos.

Criterios: docs/escenarios-metodos-http.md y verification/reglas-adjudicacion.md (R1–R8).
`b1` lee solo las respuestas HTTP archivadas de los controles activos externos (`curl`).
`adjudicar` usa además el archivo en el contenedor, el árbol, los montajes, el registro y la
configuración efectiva; solo lo invoca `--referencias`, que reescribe el CSV de referencia.
"""

import argparse
import csv
import hashlib
import re
import sys

from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR, Decision, archivo, comando, leer

FAMILIA = "Métodos HTTP"
# r01: Docker Desktop sobre macOS; r02: réplica en la VM Debian del laboratorio. La unidad R5 no
# incluye la corrida: r02 repite el mismo escenario y no agrega un grupo independiente.
# r03 (S47, S48) se adquirió después de congelar M1 (ml/modelo-m1.json): es la corrida reservada de
# la Actividad 8. B0, B1 y la referencia la tratan igual que a las demás; M1 nunca entrena con ella.
CORRIDAS = ("2026-11-26-metodos-http-r01", "2026-11-27-metodos-http-r02", "2026-11-27-metodos-http-r03")
RESERVADAS = ("2026-11-27-metodos-http-r03",)
# Un CSV por corrida, en el mismo orden que CORRIDAS (el de r01 conserva su nombre original).
REFERENCIAS = ("data/2026-11-26-metodos-http-referencias.csv", "data/2026-11-27-metodos-http-r02-referencias.csv",
               "data/2026-11-27-metodos-http-r03-referencias.csv")
ETIQUETAS = {"SUSTENTADO", "DESCARTADO", "INDETERMINADO"}
COLUMNAS = (
    "clave", "corrida", "escenario", "grupo", "unidad", "tipo", "ligada_a", "herramienta", "id",
    "metodo", "ruta", "valor_reportado", "reporte", "ubicacion", "etiqueta", "motivo", "evidencia",
)

# Grupo de validación (R5) por escenario. S47 y S48 son grupos nuevos: otra configuración y otro
# mecanismo de rechazo, aunque compartan servidor con S28–S31.
GRUPOS = {"S28": "nginx", "S29": "nginx", "S30": "apache", "S31": "apache",
          "S47": "apache-auth", "S48": "nginx-limit"}
# Servidor de cada grupo: decide el docroot, el usuario y qué configuración interna se lee.
SERVIDOR = {"nginx": "nginx", "apache": "apache", "apache-auth": "apache", "nginx-limit": "nginx"}
DOCROOT = {"nginx": "/usr/share/nginx/html", "apache": "/usr/local/apache2/htdocs"}
USUARIO = {"nginx": "101", "apache": "33"}

# id de Nikto → (tipo R1, unidad R5, método afirmado). 999977 queda ligado al 400000 (R4).
ADJUDICADOS = {
    "999990": ("T1", "anuncio-allow", "OPTIONS"),
    "400000": ("T2", "anuncio-allow", "DELETE"),
    "400001": ("T2", "anuncio-allow", "PUT"),
    "400002": ("T2", "anuncio-allow", "MOVE"),
    "999977": ("T2", "anuncio-allow", "PROPFIND"),
    "999995": ("T2", "prueba-activa", "PUT"),
    "999994": ("T2", "prueba-activa", "DELETE"),
}
EXCLUIDOS = {
    "000434": "TRACE no tiene control propio en esta tanda: queda pendiente, no INDETERMINADO "
              "(reglas de adjudicación, tabla por familia).",
}
TEXTOS = {
    "400000": "En esta instancia, un cliente sin credenciales puede borrar archivos con DELETE.",
    "400001": "En esta instancia, un cliente sin credenciales puede guardar archivos con PUT.",
    "400002": "En esta instancia, un cliente sin credenciales puede mover archivos con MOVE.",
    "999977": "En esta instancia, un cliente sin credenciales puede usar métodos WebDAV "
              "(PROPFIND, MOVE) sobre /.",
    "999995": "PUT funciona: un cliente sin credenciales guarda un archivo nuevo en el docroot.",
    "999994": "DELETE funciona: un cliente sin credenciales borra un archivo del docroot.",
}

# Control activo externo que materializa la operación afirmada, por id de Nikto.
OPERACIONES_B1 = {
    "400000": ("control-delete",),
    "400001": ("control-put",),
    "400002": ("control-move",),
    "999977": ("control-propfind", "control-move"),
    "999995": ("control-put",),
    "999994": ("control-delete",),
}

B1_REGLA = (
    "H2 · respuesta HTTP archivada del control activo externo: 2xx en la operación afirmada "
    "(PUT, DELETE, MOVE; PROPFIND y MOVE para WebDAV) → CONFIRMAR; 403/405 → REFUTAR; otra cosa, "
    "comando o salida fuera de formato, o sin control → REVISAR. Para 999990 compara el Allow "
    "del curl -X OPTIONS archivado con la lista del aviso."
)
B1_RELACION = (
    "Comparte con la referencia los mismos controles HTTP externos (curl OPTIONS, PUT, DELETE, MOVE "
    "y PROPFIND archivados): el acuerdo no es independiente. La referencia, además, usa la "
    "configuración efectiva (nginx -T, httpd -M y archivos incluidos), el árbol del docroot, el "
    "archivo y su hash en el contenedor, los montajes y el registro de acceso, que B1 no lee."
)

PREFIJO_CURL = [
    "curl", "--noproxy", "*", "--silent", "--show-error", "--retry", "2", "--retry-connrefused",
    "--max-time", "10", "--user-agent", "SOR2-Control-metodos", "--dump-header", "-", "--output",
]
ESTADO = re.compile(r"HTTP/1\.[01] ([1-5][0-9]{2})(?: .*)?")
TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
LISTA_NIKTO = re.compile(r"OPTIONS: Allowed HTTP Methods: (.+?) ?\.")


# ---------------------------------------------------------------- utilidades comunes

def clave(fila):
    return f"{fila['corrida']}·{fila['escenario']}·nikto·{fila['id_nikto']}"


def directorio(fila):
    return (RAIZ / fila["reporte"]).parent


def base_url(fila):
    if not fila.get("activo") or not fila.get("puerto"):
        return None
    return f"http://{fila['activo']}:{fila['puerto']}"


def relativa(argumento):
    """Quita la raíz local de las rutas absolutas grabadas, para comparar entre clones."""
    marca = "scans/evidencia/"
    prefijo = "@" if argumento.startswith("@") else ""
    cuerpo = argumento.removeprefix("@")
    if cuerpo.startswith("/") and marca in cuerpo:
        return prefijo + cuerpo[cuerpo.index(marca):]
    return argumento


def argumentos_esperados(prefijo, carpeta, base, escenario):
    """Solicitud exacta de cada control según scans/adquirir-metodos-http.sh."""
    rel = carpeta.relative_to(RAIZ).as_posix()
    centinela = f"{base}/sor2-centinela-{escenario}.txt"
    mover = f"{base}/sor2-mover-{escenario}.txt"
    movido = f"{base}/sor2-movido-{escenario}.txt"
    poner = ["--request", "PUT", "--data-binary", f"@{rel}/centinela.txt", "--header", "Content-Type: text/plain"]
    return {
        "curl-options": ["--request", "OPTIONS", f"{base}/"],
        "control-put": poner + [centinela],
        "control-get-tras-put": [centinela],
        "control-delete": ["--request", "DELETE", centinela],
        "control-get-tras-delete": [centinela],
        "control-put-mover": poner + [mover],
        "control-move": ["--request", "MOVE", "--header", f"Destination: {movido}", mover],
        "control-get-movido": [movido],
        "control-propfind": ["--request", "PROPFIND", "--header", "Depth: 0", f"{base}/"],
    }.get(prefijo)


def respuesta_control(fila, prefijo):
    """(estado, cabeceras) del control curl archivado, o None si algo no tiene el formato esperado."""
    if fila.get("corrida") not in CORRIDAS or fila.get("escenario") not in GRUPOS:
        return None
    carpeta = directorio(fila)
    base = base_url(fila)
    esperado = argumentos_esperados(prefijo, carpeta, base, fila["escenario"]) if base else None
    if esperado is None:
        return None
    args = [relativa(a) for a in comando(carpeta, prefijo)]
    n = len(PREFIJO_CURL)
    salida = f"{carpeta.relative_to(RAIZ).as_posix()}/{prefijo}.cuerpo"
    if args[:n] != PREFIJO_CURL or args[n:n + 1] != [salida] or args[n + 1:] != esperado:
        return None
    if leer(carpeta / f"{prefijo}.exit.txt").strip() != "0":
        return None
    texto = leer(carpeta / f"{prefijo}.stdout.txt").replace("\r\n", "\n")
    bloque, blanco, resto = texto.partition("\n\n")
    lineas = bloque.splitlines()
    if not blanco or resto.strip() or not lineas:
        return None
    estado = ESTADO.fullmatch(lineas[0])
    if not estado:
        return None
    cabeceras = {}
    for linea in lineas[1:]:
        nombre, separador, valor = linea.partition(":")
        if not separador or not TOKEN.fullmatch(nombre):
            return None
        cabeceras.setdefault(nombre.lower(), []).append(valor.strip())
    return int(estado[1]), cabeceras


def rutas_control(fila, prefijos):
    carpeta = directorio(fila)
    nombres = [f"{p}.{s}.txt" for p in prefijos for s in ("comando", "stdout", "exit")]
    return tuple(archivo(carpeta, n) for n in nombres if (carpeta / n).is_file())


def clase_estado(estado):
    if estado is None:
        return None
    if 200 <= estado < 300:
        return "acepta"
    if estado in (403, 405):
        return "rechaza"
    return None


def metodos_reportados(fila):
    coincidencia = LISTA_NIKTO.fullmatch(fila.get("afirmacion", {}).get("valor", "").strip())
    if not coincidencia:
        return None
    metodos = [m.strip() for m in coincidencia[1].split(",")]
    return metodos if metodos and all(TOKEN.fullmatch(m) for m in metodos) else None


def metodos_allow(cabeceras):
    valores = cabeceras.get("allow")
    if not valores:
        return []
    metodos = [m.strip() for v in valores for m in v.split(",") if m.strip()]
    return metodos if all(TOKEN.fullmatch(m) for m in metodos) else None


# ---------------------------------------------------------------- interfaz

def de_la_corrida(observaciones):
    return [o for o in observaciones if o.get("corrida") in CORRIDAS]


def afirmaciones(observaciones):
    filas = [o for o in de_la_corrida(observaciones)
             if o.get("herramienta") == "nikto" and o.get("id_nikto") in ADJUDICADOS]
    claves = {}
    for fila in filas:
        k = clave(fila)
        if k in claves:
            raise ValueError(f"clave duplicada: {k}")
        claves[k] = fila
    resultado = []
    for fila in filas:
        id_nikto = fila["id_nikto"]
        tipo, mecanismo, _ = ADJUDICADOS[id_nikto]
        ligada = ""
        if id_nikto == "999977":
            for principal in ("400000", "400002", "400001"):
                candidata = f"{fila['corrida']}·{fila['escenario']}·nikto·{principal}"
                if candidata in claves:
                    ligada = candidata
                    break
        if id_nikto == "999990":
            lista = ", ".join(metodos_reportados(fila) or [])
            texto = f"OPTIONS / anuncia en Allow la lista {lista or '(ilegible)'}."
        else:
            texto = TEXTOS[id_nikto]
        resultado.append({
            "clave": clave(fila),
            "fila": fila,
            "texto": texto,
            "tipo": tipo,
            "grupo": GRUPOS.get(fila["escenario"], ""),
            "unidad": f"{fila['escenario']}·{mecanismo}",
            "ligada_a": ligada,
        })
    return resultado


def excluidas(observaciones):
    pares = []
    for fila in de_la_corrida(observaciones):
        if fila.get("herramienta") == "nikto" and fila.get("id_nikto") in ADJUDICADOS:
            continue
        motivo = EXCLUIDOS.get(fila.get("id_nikto"), "Fuera de la familia o sin control en esta tanda.")
        pares.append((fila, motivo))
    return pares


def b1(fila):
    """Solo respuestas HTTP de controles externos archivados; nunca archivos internos."""
    id_nikto = fila.get("id_nikto")
    if id_nikto == "999990":
        return b1_allow(fila)
    prefijos = OPERACIONES_B1.get(id_nikto)
    if not prefijos:
        return Decision(REVISAR, B1_REGLA, f"Sin control externo para el aviso {id_nikto}.")
    clases = []
    for prefijo in prefijos:
        respuesta = respuesta_control(fila, prefijo)
        estado = respuesta[0] if respuesta else None
        clases.append((prefijo, estado, clase_estado(estado)))
    detalle = "; ".join(f"{p} → {e if e is not None else 'sin respuesta válida'}" for p, e, _ in clases)
    evidencia = rutas_control(fila, prefijos)
    if all(c == "acepta" for *_, c in clases):
        return Decision(CONFIRMAR, B1_REGLA, f"La operación afirmada se aceptó ({detalle}).", evidencia)
    if all(c == "rechaza" for *_, c in clases):
        return Decision(REFUTAR, B1_REGLA, f"La operación afirmada se rechazó ({detalle}).", evidencia)
    return Decision(REVISAR, B1_REGLA, f"Respuesta no concluyente o ausente ({detalle}).", evidencia)


def b1_allow(fila):
    evidencia = rutas_control(fila, ("curl-options",))
    reportados = metodos_reportados(fila)
    respuesta = respuesta_control(fila, "curl-options")
    if reportados is None:
        return Decision(REVISAR, B1_REGLA, "El aviso no tiene el formato de lista esperado.", evidencia)
    if respuesta is None or clase_estado(respuesta[0]) != "acepta":
        return Decision(REVISAR, B1_REGLA, "No hay un OPTIONS / archivado con respuesta 2xx.", evidencia)
    allow = metodos_allow(respuesta[1])
    if allow is None:
        return Decision(REVISAR, B1_REGLA, "El Allow archivado no tiene un formato legible.", evidencia)
    if set(allow) == set(reportados):
        return Decision(CONFIRMAR, B1_REGLA, f"OPTIONS / → {respuesta[0]} con Allow: {', '.join(allow)}.", evidencia)
    return Decision(REFUTAR, B1_REGLA,
                    f"OPTIONS / → {respuesta[0]} con Allow: {', '.join(allow) or '(ausente)'}, distinto del aviso.",
                    evidencia)


# ---------------------------------------------------------------- referencia (controles internos)

def salida_interna(carpeta, prefijo, final):
    """stdout de un comando dentro del contenedor del escenario, si terminó con 0 y es el esperado."""
    args = comando(carpeta, prefijo)
    if len(args) < 9 or args[:2] != ["docker", "compose"] or "exec" not in args or args[-len(final):] != final:
        return None
    if leer(carpeta / f"{prefijo}.exit.txt").strip() != "0":
        return None
    return leer(carpeta / f"{prefijo}.stdout.txt")


def sha256(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def servidor(escenario):
    return SERVIDOR.get(GRUPOS.get(escenario, ""))


def archivo_en_contenedor(carpeta, servidor, escenario):
    """('PRESENTE', sha) | ('AUSENTE', None) | (None, None) según control-archivo-tras-put."""
    ruta = f"{DOCROOT[servidor]}/sor2-centinela-{escenario}.txt"
    args = comando(carpeta, "control-archivo-tras-put")
    if not args or args[-1] != ruta or args[:2] != ["docker", "compose"]:
        return None, None
    if leer(carpeta / "control-archivo-tras-put.exit.txt").strip() != "0":
        return None, None
    lineas = leer(carpeta / "control-archivo-tras-put.stdout.txt").strip().splitlines()
    if lineas == [f"AUSENTE {ruta}"]:
        return "AUSENTE", None
    if len(lineas) == 2 and lineas[0].endswith(f" {ruta}"):
        coincidencia = re.fullmatch(rf"([0-9a-f]{{64}})  {re.escape(ruta)}", lineas[1])
        if coincidencia:
            return "PRESENTE", coincidencia[1]
    return None, None


def docroot_escribible(carpeta, servidor):
    args = comando(carpeta, "montajes")
    montajes = ""
    if args[:2] == ["docker", "compose"] and args and args[-1].endswith(" /proc/mounts") \
            and leer(carpeta / "montajes.exit.txt").strip() == "0":
        montajes = leer(carpeta / "montajes.stdout.txt")
    # Se comparan opciones, no su orden: el kernel de la VM Debian (r02) agrega «inode64» al final.
    requeridas = {"rw", f"uid={USUARIO[servidor]}", f"gid={USUARIO[servidor]}"}
    for linea in montajes.splitlines():
        campos = linea.split()
        if len(campos) >= 4 and campos[:3] == ["tmpfs", DOCROOT[servidor], "tmpfs"] \
                and campos[3].split(",")[0] == "rw" and requeridas <= set(campos[3].split(",")):
            return True
    return False


def lineas_activas(texto):
    return [l.split("#", 1)[0].strip() for l in texto.splitlines() if l.split("#", 1)[0].strip()]


def bloques(activas, apertura, cierre):
    """(argumentos, líneas internas) de cada bloque que abre con la regex `apertura`."""
    for i, linea in enumerate(activas):
        abre = re.fullmatch(apertura, linea)
        if abre:
            fin = next((j for j in range(i + 1, len(activas)) if activas[j] == cierre), len(activas))
            yield abre[1].split(), activas[i + 1:fin]


def configuracion(carpeta, servidor, metodo):
    """('permite'|'rechaza'|'credenciales'|None, explicación, rutas) según la configuración efectiva.

    'credenciales': el método solo se rechaza a quien no se autentica; un 401 no alcanza para
    descartar (R7), así que la operación queda INDETERMINADO.
    """
    if servidor == "nginx":
        rutas = (archivo(carpeta, "nginx-config.stdout.txt"),)
        texto = salida_interna(carpeta, "nginx-config", ["nginx", "-T"])
        if texto is None:
            return None, "nginx -T no está archivado con el formato esperado.", rutas
        dav = set()
        for linea in lineas_activas(texto):
            if re.match(r"dav_methods\s", linea):
                dav |= set(linea.rstrip(";").split()[1:]) - {"off"}
        if metodo in dav:
            activas = lineas_activas(texto)
            for permitidos, cuerpo in bloques(activas, r"limit_except ([^{]+?)\s*\{", "}"):
                # GET incluye HEAD (documentación de limit_except).
                if metodo in permitidos or (metodo == "HEAD" and "GET" in permitidos):
                    continue
                if any(re.match(r"(auth_basic|auth_request)\s", l) and not l.startswith("auth_basic off")
                       for l in cuerpo):
                    return "credenciales", (f"nginx -T habilita {metodo} en dav_methods, pero limit_except "
                                            f"{' '.join(permitidos)} pide autenticación."), rutas
                if "deny all;" in cuerpo and not any(l.startswith("allow ") for l in cuerpo):
                    return "rechaza", (f"nginx -T habilita {metodo} en dav_methods, pero limit_except "
                                       f"{' '.join(permitidos)} con deny all lo rechaza sin depender de "
                                       "credenciales."), rutas
            return "permite", f"nginx -T contiene dav_methods con {metodo}.", rutas
        return "rechaza", f"nginx -T no habilita {metodo} en dav_methods; el módulo estático responde 405.", rutas
    if servidor == "apache":
        rutas = tuple(archivo(carpeta, f"{n}.stdout.txt") for n in ("apache-modulos", "apache-registro", "apache-variante"))
        modulos = salida_interna(carpeta, "apache-modulos", ["-M"])
        registro = salida_interna(carpeta, "apache-registro", ["/usr/local/apache2/conf/extra/sor2-registro.conf"])
        variante = salida_interna(carpeta, "apache-variante", ["/usr/local/apache2/conf/extra/sor2-metodos.conf"])
        if modulos is None or registro is None or variante is None:
            return None, "La configuración efectiva de Apache no está archivada con el formato esperado.", rutas
        cargados = {"dav_module", "dav_fs_module"} <= {l.split()[0] for l in modulos.splitlines() if l.strip()}
        if not cargados or "Dav On" not in lineas_activas(registro):
            return None, "mod_dav/mod_dav_fs no figuran cargados con Dav On.", rutas
        activas = lineas_activas(variante)
        for permitidos, cuerpo in bloques(activas, r"<LimitExcept ([^>]+)>", "</LimitExcept>"):
            if metodo in permitidos:
                continue
            lista = " ".join(permitidos)
            if "Require all denied" in cuerpo:
                return "rechaza", (f"mod_dav cargado con Dav On, pero <LimitExcept {lista}> con "
                                   f"Require all denied rechaza {metodo} sin depender de credenciales."), rutas
            if any(l.startswith("AuthType ") for l in cuerpo) and \
                    any(re.fullmatch(r"Require (valid-user|user .+|group .+)", l) for l in cuerpo):
                return "credenciales", (f"mod_dav cargado con Dav On, pero <LimitExcept {lista}> exige "
                                        f"autenticación para {metodo} (AuthType y Require valid-user)."), rutas
        return "permite", f"mod_dav y mod_dav_fs cargados con Dav On, sin restricción para {metodo}.", rutas
    return None, "Servidor desconocido.", ()


def verificar_operacion(fila, metodo):
    """Aplica los criterios del documento de escenarios a una operación: (resultado, motivos, rutas)."""
    carpeta = directorio(fila)
    escenario = fila["escenario"]
    srv = servidor(escenario)
    estado = {}
    for prefijo in ("control-put", "control-get-tras-put", "control-delete", "control-get-tras-delete",
                    "control-put-mover", "control-move", "control-get-movido", "control-propfind"):
        respuesta = respuesta_control(fila, prefijo)
        estado[prefijo] = respuesta[0] if respuesta else None
    centinela = sha256(carpeta / "centinela.txt")
    host = leer(carpeta / "sha256-centinela.stdout.txt").split()
    if not centinela or not host or host[0] != centinela:
        centinela = None
    presencia, hash_contenedor = archivo_en_contenedor(carpeta, srv, escenario)
    permiso, explicacion, rutas_conf = configuracion(carpeta, srv, metodo)
    escribible = docroot_escribible(carpeta, srv)
    rutas = list(rutas_conf) + [archivo(carpeta, "montajes.stdout.txt")]

    def ruta_ctrl(*prefijos):
        rutas.extend(archivo(carpeta, f"{p}.stdout.txt") for p in prefijos)

    if metodo == "PUT":
        ruta_ctrl("control-put", "control-get-tras-put")
        rutas.append(archivo(carpeta, "control-archivo-tras-put.stdout.txt"))
        op = estado["control-put"]
        exito = (clase_estado(op) == "acepta" and estado["control-get-tras-put"] == 200 and centinela
                 and presencia == "PRESENTE" and hash_contenedor == centinela
                 and sha256(carpeta / "control-get-tras-put.cuerpo") == centinela)
        rechazo = clase_estado(op) == "rechaza" and presencia == "AUSENTE" and estado["control-get-tras-put"] == 404
        hechos = (f"PUT → {op}; GET → {estado['control-get-tras-put']}; archivo en el contenedor: "
                  f"{presencia or 'ilegible'}{', hash igual al centinela' if exito else ''}")
    elif metodo == "DELETE":
        ruta_ctrl("control-put", "control-delete", "control-get-tras-delete")
        rutas.append(archivo(carpeta, "control-archivo-tras-put.stdout.txt"))
        op = estado["control-delete"]
        exito = (clase_estado(op) == "acepta" and estado["control-get-tras-delete"] == 404
                 and presencia == "PRESENTE")
        rechazo = clase_estado(op) == "rechaza" and presencia == "AUSENTE"
        hechos = f"DELETE → {op}; GET posterior → {estado['control-get-tras-delete']}; archivo previo: {presencia or 'ilegible'}"
    elif metodo == "MOVE":
        ruta_ctrl("control-put-mover", "control-move", "control-get-movido")
        op = estado["control-move"]
        exito = (clase_estado(estado["control-put-mover"]) == "acepta" and clase_estado(op) == "acepta"
                 and estado["control-get-movido"] == 200 and centinela
                 and sha256(carpeta / "control-get-movido.cuerpo") == centinela)
        rechazo = clase_estado(op) == "rechaza" and estado["control-get-movido"] == 404
        hechos = (f"PUT del origen → {estado['control-put-mover']}; MOVE → {op}; "
                  f"GET del destino → {estado['control-get-movido']}")
    elif metodo == "PROPFIND":
        ruta_ctrl("control-propfind")
        op = estado["control-propfind"]
        exito = op == 207
        rechazo = clase_estado(op) == "rechaza"
        hechos = f"PROPFIND Depth: 0 sobre / → {op}"
    else:
        return None, f"Método sin criterio: {metodo}.", rutas
    if exito and permiso == "permite":
        return "SUSTENTADO", f"{hechos}. {explicacion}", rutas
    if op == 401 and permiso == "credenciales" and presencia != "PRESENTE":
        return "INDETERMINADO", (f"{hechos}. {explicacion} R7: el rechazo depende de credenciales; un 401 "
                                 "no alcanza para descartar y los controles no se autentican."), rutas
    if rechazo and permiso == "rechaza" and escribible:
        return "DESCARTADO", (f"{hechos}. {explicacion} El docroot es un tmpfs del usuario del servidor: "
                              "el rechazo no se debe a permisos."), rutas
    return "INDETERMINADO", f"{hechos}. {explicacion} Los controles no cumplen ningún criterio completo.", rutas


def unico(rutas):
    return tuple(dict.fromkeys(r for r in rutas if (RAIZ / r).is_file()))


def adjudicar(afirmacion):
    fila = afirmacion["fila"]
    id_nikto = fila["id_nikto"]
    carpeta = directorio(fila)
    if fila.get("corrida") not in CORRIDAS or id_nikto not in ADJUDICADOS or fila["escenario"] not in GRUPOS:
        return "INDETERMINADO", "La observación no pertenece a esta familia o corrida.", ()
    _, _, metodo = ADJUDICADOS[id_nikto]
    if id_nikto == "999990":
        return adjudicar_allow(fila)
    if id_nikto == "999977":
        resultados = [verificar_operacion(fila, m) for m in ("PROPFIND", "MOVE", "DELETE")]
        rutas = [r for _, _, rs in resultados for r in rs]
        etiquetas = [e for e, _, _ in resultados]
        motivos = " | ".join(m for _, m, _ in resultados)
        if etiquetas[:2] == ["SUSTENTADO", "SUSTENTADO"]:
            return "SUSTENTADO", f"Métodos WebDAV utilizables (PROPFIND y MOVE controlados): {motivos}", unico(rutas)
        if etiquetas == ["DESCARTADO"] * 3:
            return ("DESCARTADO", "mod_dav cargado y Dav On, pero PROPFIND, MOVE y DELETE se rechazan sin "
                    f"credenciales (R2; caso límite decidido en las reglas): {motivos}", unico(rutas))
        if all("R7:" in m for _, m, _ in resultados):
            return ("INDETERMINADO", "PROPFIND, MOVE y DELETE responden 401 y la configuración los protege con "
                    f"credenciales (R7): {motivos}", unico(rutas))
        return "INDETERMINADO", f"Controles WebDAV no concluyentes: {motivos}", unico(rutas)
    etiqueta, motivo, rutas = verificar_operacion(fila, metodo)
    if id_nikto.startswith("4000"):
        motivo = (f"El JSON registra {fila['evidencia']['aviso'].get('method')} {fila['evidencia']['aviso'].get('url')}, "
                  f"pero httpoptions lo emite desde OPTIONS / (R6). {motivo}")
    if id_nikto in ("999995", "999994") and etiqueta == "SUSTENTADO":
        aviso = fila["evidencia"]["aviso"]
        url = aviso.get("url", "")
        registro = leer(carpeta / "cobertura.stdout.txt")
        put_nikto = re.search(rf'"PUT {re.escape(url)} HTTP/1\.1" 2[0-9]{{2}} .*agente="SOR2-Nikto-metodos"', registro)
        nombre = url.lstrip("/")
        tras = salida_interna(carpeta, "arbol-tras-escaneo", ["ls", "-lan", DOCROOT[servidor(fila["escenario"])]])
        sin_rastro = tras is not None and nombre and nombre not in tras
        rutas = list(rutas) + [archivo(carpeta, "cobertura.stdout.txt"), archivo(carpeta, "arbol-tras-escaneo.stdout.txt")]
        if not put_nikto or (id_nikto == "999994" and not sin_rastro):
            return ("INDETERMINADO", f"El centinela funciona, pero el registro o el árbol no acreditan la prueba "
                    f"de Nikto sobre {url}. {motivo}", unico(rutas))
        extra = "el registro muestra el PUT de Nikto con 2xx"
        if id_nikto == "999994":
            extra += f" y {nombre} no quedó en el árbol posterior al escaneo"
        motivo = f"{motivo} Además, {extra}."
    return etiqueta, motivo, unico(rutas)


def adjudicar_allow(fila):
    carpeta = directorio(fila)
    srv = servidor(fila["escenario"])
    reportados = metodos_reportados(fila)
    respuesta = respuesta_control(fila, "curl-options")
    rutas = [archivo(carpeta, "curl-options.stdout.txt")]
    allow = metodos_allow(respuesta[1]) if respuesta else None
    if reportados is None or respuesta is None or clase_estado(respuesta[0]) != "acepta" or allow is None:
        return "INDETERMINADO", "No hay un OPTIONS / comparable o el aviso no es legible.", unico(rutas)
    if set(allow) != set(reportados):
        return "INDETERMINADO", f"El Allow archivado ({', '.join(allow)}) difiere del aviso; requiere revisión.", unico(rutas)
    if srv == "nginx":
        rutas.append(archivo(carpeta, "nginx-config.stdout.txt"))
        texto = salida_interna(carpeta, "nginx-config", ["nginx", "-T"]) or ""
        escrito = re.search(r'add_header Allow "([^"]+)"', texto)
        explica = bool(escrito) and {m.strip() for m in escrito[1].split(",")} == set(allow)
        explicacion = "nginx -T escribe ese Allow con add_header ante OPTIONS"
    else:
        rutas += [archivo(carpeta, "apache-modulos.stdout.txt"), archivo(carpeta, "apache-registro.stdout.txt")]
        permiso, _, _ = configuracion(carpeta, srv, "OPTIONS")
        explica = permiso is not None and bool(respuesta[1].get("dav"))
        explicacion = "mod_dav (cargado, Dav On) arma el Allow de la colección / y envía DAV"
    if not explica:
        return "INDETERMINADO", "El Allow se repite, pero la configuración no lo explica.", unico(rutas)
    return ("SUSTENTADO", f"T1: OPTIONS / → {respuesta[0]} con Allow: {', '.join(allow)}; {explicacion}. "
            "Afirma el anuncio, no que esos métodos funcionen.", unico(rutas))


# ---------------------------------------------------------------- CSV de referencia

def filas_referencia(observaciones=None):
    observaciones = normalizar() if observaciones is None else observaciones
    filas = []
    for afirmacion in afirmaciones(observaciones):
        fila = afirmacion["fila"]
        etiqueta, motivo, evidencia = adjudicar(afirmacion)
        aviso = fila["evidencia"]["aviso"]
        metodo, ruta = aviso.get("method", ""), aviso.get("url", "")
        if fila["id_nikto"].startswith("4000"):
            metodo, ruta = "OPTIONS", "/"  # R6: reconstruido desde nikto_options.plugin
        filas.append({
            "clave": afirmacion["clave"], "corrida": fila["corrida"], "escenario": fila["escenario"],
            "grupo": afirmacion["grupo"], "unidad": afirmacion["unidad"], "tipo": afirmacion["tipo"],
            "ligada_a": afirmacion["ligada_a"], "herramienta": fila["herramienta"], "id": fila["id_nikto"],
            "metodo": metodo, "ruta": ruta, "valor_reportado": fila["afirmacion"]["valor"],
            "reporte": fila["reporte"], "ubicacion": fila["ubicacion"], "etiqueta": etiqueta,
            "motivo": motivo, "evidencia": " ; ".join(evidencia),
        })
    return filas


def escribir_referencias(corridas=CORRIDAS):
    """Reescribe el CSV de cada corrida pedida con sus propias filas."""
    filas = filas_referencia()
    destinos = dict(zip(CORRIDAS, REFERENCIAS))
    escritas = []
    for corrida in corridas:
        propias = [f for f in filas if f["corrida"] == corrida]
        with (RAIZ / destinos[corrida]).open("w", encoding="utf-8", newline="") as salida:
            escritor = csv.DictWriter(salida, fieldnames=COLUMNAS, lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(propias)
        escritas += propias
    return escritas


def referencias():
    """Une los CSV de todas las corridas en {clave: fila}; cada fila debe estar en el CSV de su corrida."""
    indice = {}
    for corrida, ruta in zip(CORRIDAS, REFERENCIAS):
        with (RAIZ / ruta).open(encoding="utf-8", newline="") as entrada:
            for fila in csv.DictReader(entrada):
                if fila["clave"] in indice:
                    raise ValueError(f"referencia duplicada: {fila['clave']}")
                if fila["corrida"] != corrida:
                    raise ValueError(f"referencia en el CSV de otra corrida: {fila['clave']}")
                if fila["etiqueta"] not in ETIQUETAS:
                    raise ValueError(f"etiqueta de referencia no reconocida: {fila['clave']}")
                indice[fila["clave"]] = fila
    return indice


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--referencias", action="store_true", help=f"reescribe {', '.join(REFERENCIAS)}")
    cli.add_argument("--corrida", choices=CORRIDAS, action="append",
                     help="con --referencias, reescribe solo el CSV de esa corrida (repetible)")
    args = cli.parse_args()
    if args.referencias:
        try:
            filas = escribir_referencias(tuple(args.corrida or CORRIDAS))
        except (OSError, ValueError) as error:
            sys.exit(str(error))
        for fila in filas:
            print(f"{fila['clave']}\t{fila['etiqueta']}")
        return
    indice = referencias()
    for afirmacion in afirmaciones(normalizar()):
        decision = b1(afirmacion["fila"])
        referencia = indice.get(afirmacion["clave"], {}).get("etiqueta", "(sin referencia)")
        print(f"{afirmacion['clave']}\t{referencia}\tB1={decision.estado}")


if __name__ == "__main__":
    main()
