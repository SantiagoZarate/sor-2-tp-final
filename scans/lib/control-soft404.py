"""Control independiente de avisos de Nikto ante soft-404 con contenido dinámico.

Uso: python3 -I control-soft404.py <base-http> <nikto.json> <dir-cuerpos> <agente>

Por cada aviso del JSON nativo hace tres GET sin pasar por Nikto:
  informada   -> la ruta del aviso
  repeticion  -> la misma ruta otra vez (muestra si el cuerpo cambia solo)
  ausente     -> una ruta aleatoria del mismo directorio y extensión
y compara SHA-256 del cuerpo crudo y del cuerpo normalizado. La normalización
solo reemplaza el valor de los dos tokens conocidos del laboratorio
(data-solicitud="..." y name="csrf" value="..."). Escribe un TSV por stdout.
Guarda los cuerpos de los avisos cuya ruta informada no coincide con la ausente
y de los primeros MUESTRA avisos en orden del JSON.

Desde r02, el TSV agrega al final la columna sha_crudo_ausente (SHA-256 del
cuerpo crudo de la ruta aleatoria) sin quitar ni reordenar las anteriores, y
guarda NNNN-ausente.cuerpo también cuando ese cuerpo crudo difiere del de la
ruta informada. Así un control sin normalización puede comparar los dos crudos.
"""
import hashlib
import http.client
import json
import re
import secrets
import string
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit

MUESTRA = 5
TOKENS = (
    re.compile(rb'(data-solicitud=")[^"]*(")'),
    re.compile(rb'(name="csrf" value=")[^"]*(")'),
)


def normalizar(cuerpo):
    for patron in TOKENS:
        cuerpo = patron.sub(rb"\1TOKEN\2", cuerpo)
    return cuerpo


def sha(datos):
    return hashlib.sha256(datos).hexdigest()


def ruta_ausente(ruta):
    camino = urlsplit(ruta).path
    directorio, _, nombre = camino.rpartition("/")
    if nombre == "":
        sufijo = "/"
        directorio, _, _ = directorio.rpartition("/")
    else:
        punto = nombre.rfind(".")
        sufijo = nombre[punto:] if punto > 0 else ""
    azar = "".join(secrets.choice(string.ascii_lowercase) for _ in range(12))
    return f"{directorio}/sor2-ausente-{azar}{sufijo}"


def pedir(base, ruta, agente):
    partes = urlsplit(base)
    conexion = http.client.HTTPConnection(partes.hostname, partes.port, timeout=10)
    try:
        conexion.request("GET", quote(ruta, safe="/?&=%:;@+,!$'()*~#[]-._"),
                         headers={"User-Agent": agente, "Host": partes.netloc})
        respuesta = conexion.getresponse()
        return respuesta.status, respuesta.getheader("Content-Type", "-"), respuesta.read()
    finally:
        conexion.close()


def main():
    base, reporte, dir_cuerpos, agente = sys.argv[1:5]
    dir_cuerpos = Path(dir_cuerpos)
    dir_cuerpos.mkdir()
    datos = json.loads(Path(reporte).read_text())
    avisos = [v for host in datos for v in host.get("vulnerabilities", [])]
    columnas = ["n", "id", "url", "msg", "estado_informada", "tipo_informada",
                "sha_crudo_informada", "sha_crudo_repeticion", "sha_norm_informada",
                "ruta_ausente", "estado_ausente", "sha_norm_ausente", "igual_a_ausente",
                "sha_crudo_ausente"]
    print("\t".join(columnas))
    iguales = distintos = 0
    for n, aviso in enumerate(avisos, 1):
        ruta = aviso.get("url", "")
        e1, t1, c1 = pedir(base, ruta, agente)
        _, _, c2 = pedir(base, ruta, agente)
        ausente = ruta_ausente(ruta)
        e3, _, c3 = pedir(base, ausente, agente)
        igual = e1 == e3 and sha(normalizar(c1)) == sha(normalizar(c3))
        iguales += igual
        distintos += not igual
        print("\t".join(str(x) for x in [
            n, aviso.get("id", ""), ruta, aviso.get("msg", "").replace("\t", " "), e1, t1,
            sha(c1), sha(c2), sha(normalizar(c1)), ausente, e3, sha(normalizar(c3)),
            "SI" if igual else "NO", sha(c3)]))
        if n <= MUESTRA or not igual:
            (dir_cuerpos / f"{n:04d}-informada.cuerpo").write_bytes(c1)
            (dir_cuerpos / f"{n:04d}-repeticion.cuerpo").write_bytes(c2)
        if n <= MUESTRA or not igual or c3 != c1:
            (dir_cuerpos / f"{n:04d}-ausente.cuerpo").write_bytes(c3)
    print(f"# avisos={len(avisos)} iguales_a_ausente={iguales} distintos={distintos}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
