"""Rasgos de M1: solo lo que un revisor ve desde afuera (regla R8).

Reutiliza los lectores de evidencia externa que ya usa B1 en cada familia; nunca lee el
inventario, la configuración, `stat`, `/proc`, los registros del servidor ni `data/`.
Un rasgo que no aplica a la familia vale 0; si falta el control, se marca en `*_falta`.
"""

from email.utils import parsedate_to_datetime

from verification.baselines import CONFIRMAR, REFUTAR, REVISAR
from verification.familias import etag_inodos as etag
from verification.familias import identificacion_servicios as ident
from verification.familias import metodos_http as metodos
from verification.familias import soft404_dinamico as soft404

FAMILIAS = {
    metodos.FAMILIA: "metodos",
    etag.FAMILIA: "etag",
    soft404.FAMILIA: "soft404",
    ident.FAMILIA: "ident",
}
CAMPOS_IDENT = {ident.NOMBRE: "nombre", ident.PRODUCTO: "producto", ident.VERSION: "version",
                ident.NIKTO_OUTDATED: "outdated"}

RASGOS_B1 = ("b1_confirmar", "b1_refutar", "b1_revisar")
COLUMNAS = (
    *(f"familia_{f}" for f in FAMILIAS.values()),
    "herramienta_nikto",
    *RASGOS_B1,
    # Métodos HTTP: control activo externo de la operación y Allow de OPTIONS.
    "metodos_control_acepta", "metodos_control_rechaza", "metodos_control_falta",
    # ETag: coherencia del ETag con Content-Length y Last-Modified del mismo recurso.
    "etag_tamano_coherente", "etag_mtime_coherente", "etag_falta",
    # Soft-404: comparación de la ruta informada con una ruta aleatoria y con su repetición.
    "soft404_estado_200", "soft404_igual_a_aleatoria", "soft404_cuerpo_cambia",
    "soft404_aleatoria_otro_estado", "soft404_falta",
    # Identificación: cómo dedujo Nmap el dato y qué muestran las sondas externas.
    "ident_nmap_sondeo", "ident_nmap_conf",
    *(f"ident_campo_{c}" for c in CAMPOS_IDENT.values()),
    "ident_sonda_responde", "ident_protocolo_coincide", "ident_banner_coincide",
    "ident_banner_contradice", "ident_falta",
)


def _metodos(fila, r):
    prefijos = metodos.OPERACIONES_B1.get(fila.get("id_nikto"), ())
    clases = [metodos.clase_estado((metodos.respuesta_control(fila, p) or (None,))[0]) for p in prefijos]
    if not clases or None in clases:
        r["metodos_control_falta"] = 1
        return
    r["metodos_control_acepta"] = int(all(c == "acepta" for c in clases))
    r["metodos_control_rechaza"] = int(all(c == "rechaza" for c in clases))


def _etag(fila, r):
    ruta = etag._aviso(fila).get("url")
    cabeceras = etag.cabeceras_head(etag._directorio(fila), fila, ruta)
    valores = [etag._unica(cabeceras, n) if cabeceras else None
               for n in ("etag", "content-length", "last-modified")]
    decodificado = etag.decodificar_etag(valores[0]) if valores[0] else None
    try:
        lm = int(parsedate_to_datetime(valores[2]).timestamp())
        largo = int(valores[1])
    except (TypeError, ValueError, IndexError, OverflowError):
        decodificado = None
    if decodificado is None:
        r["etag_falta"] = 1
        return
    _, tamano, mtime = decodificado
    r["etag_tamano_coherente"] = int(tamano == largo)
    r["etag_mtime_coherente"] = int(abs(mtime - lm) <= etag.TOLERANCIA_MTIME)


def _soft404(fila, r):
    control = soft404.fila_control(fila)
    if control is None:
        r["soft404_falta"] = 1
        return
    corrida, escenario, n = fila["corrida"], fila["escenario"], control["n"]
    estado, ausente = control["estado_informada"], control["estado_ausente"]
    sha_inf = control["sha_crudo_informada"]
    sha_aus = control.get("sha_crudo_ausente") or None
    if sha_aus is None:  # r01 no tiene la columna: el mismo respaldo que usa B1.
        _, crudo_inf = soft404.cuerpo(corrida, escenario, n, "informada")
        _, crudo_aus = soft404.cuerpo(corrida, escenario, n, "ausente")
        if crudo_inf is not None and crudo_aus is not None and soft404.sha(crudo_inf) == sha_inf:
            sha_aus = soft404.sha(crudo_aus)
    r["soft404_estado_200"] = int(estado == "200")
    r["soft404_igual_a_aleatoria"] = int(sha_aus is not None and estado == ausente and sha_inf == sha_aus)
    r["soft404_cuerpo_cambia"] = int(sha_inf != control["sha_crudo_repeticion"])
    r["soft404_aleatoria_otro_estado"] = int(estado != ausente)


def _ident(fila, r):
    campo = ident.campo_de(fila)
    r[f"ident_campo_{CAMPOS_IDENT[campo]}"] = 1
    if fila["herramienta"] == "nmap":
        servicio = fila["evidencia"]["service"]
        r["ident_nmap_sondeo"] = int(servicio.get("method") == "probed")
        r["ident_nmap_conf"] = int(servicio.get("conf", 0)) / 10
    try:
        externo = ident.sondas(ident.directorio_de(fila), ident.puerto_publicado(fila))
    except ident.FormatoInesperado:
        r["ident_falta"] = 1
        return
    protocolos = externo["protocolos"]
    r["ident_sonda_responde"] = int(bool(protocolos))
    if campo == ident.NOMBRE:
        r["ident_protocolo_coincide"] = int(fila["afirmacion"]["valor"] in protocolos)
        return
    identidad, version = ident.afirmado(fila)
    if identidad is None:
        r["ident_falta"] = 1
        return
    r["ident_protocolo_coincide"] = int(ident.IDENTIDADES[identidad]["protocolo"] in protocolos)
    for otra, otra_version, _ in externo["identificaciones"]:
        if otra is None:
            continue
        if otra != identidad or (version and otra_version and otra_version != version):
            r["ident_banner_contradice"] = 1
        else:
            r["ident_banner_coincide"] = 1


EXTRACTORES = {"metodos": _metodos, "etag": _etag, "soft404": _soft404, "ident": _ident}


def rasgos(familia, afirmacion, decision_b1):
    """Vector de rasgos (dict con las claves de COLUMNAS) de una afirmación de `familia`."""
    nombre = FAMILIAS[familia]
    fila = afirmacion["fila"]
    r = dict.fromkeys(COLUMNAS, 0)
    r[f"familia_{nombre}"] = 1
    r["herramienta_nikto"] = int(fila["herramienta"] == "nikto")
    r[{CONFIRMAR: "b1_confirmar", REFUTAR: "b1_refutar", REVISAR: "b1_revisar"}[decision_b1.estado]] = 1
    EXTRACTORES[nombre](fila, r)
    return r
