"""Reporte técnico reproducible de un escenario (Actividad 8).

Uso: `uv run python -B -m reports.generar <corrida> <escenario>` escribe reports/<corrida>-<escenario>.md.
También corre con `python3 -B`: M1 se aplica desde ml/modelo-m1.json, sin scikit-learn.

El reporte cubre cada observación normalizada del escenario en esa corrida, incluidas las que no
se adjudican (con su motivo). Separa siempre la **confianza estimada de M1** (una probabilidad
aprendida de otros escenarios) de la **confirmación empírica** (controles ejecutados y su resultado).
Es determinista: no escribe la hora de generación ni nada que dependa del entorno.
"""

import argparse
import hashlib
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import PurePosixPath

from ml import congelado as m1_congelado
from ml.rasgos import rasgos
from parser.normalizar import RAIZ, normalizar
from verification.baselines import CONFIRMAR, REFUTAR
from verification.comparar_familias import cargar_familias, corridas, evaluar, representativas, reservadas

DESTINO = RAIZ / "reports"

# Acciones recomendadas por familia × etiqueta de la referencia. Se recomienda sobre la afirmación
# adjudicada, nunca sobre el impacto (regla general de reglas-adjudicacion.md).
ACCIONES = {
    "Métodos HTTP": {
        "SUSTENTADO": "Deshabilitar los métodos de escritura que no se usen (`dav_methods off`, quitar `Dav On`) "
                      "o exigir autenticación con `limit_except`/`<LimitExcept>`; repetir el control del centinela "
                      "para comprobar el cierre.",
        "DESCARTADO": "No hay acción sobre los métodos: el anuncio no se corresponde con la operación. Opcional: "
                      "alinear `Allow` con lo que el servidor ejecuta para no generar el aviso. Registrar el "
                      "falso positivo con la evidencia del control.",
        "INDETERMINADO": "Repetir el control con credenciales autorizadas, en un alcance acordado y con un "
                         "centinela propio, para saber si el método funciona para usuarios autenticados. Revisar "
                         "quién tiene esas credenciales. Mientras tanto, no confirmar ni descartar el aviso.",
    },
    "ETag con inodo": {
        "SUSTENTADO": "Quitar el inodo del ETag (`FileETag MTime Size` en Apache) y verificar el nuevo formato.",
        "DESCARTADO": "No hay fuga de inodo: el ETag no lo contiene. Registrar el falso positivo con la "
                      "comparación de `stat`.",
        "INDETERMINADO": "Obtener el `stat` del archivo servido para comparar el ETag con el inodo real.",
    },
    "Recursos reportados (soft-404 dinámico)": {
        "SUSTENTADO": "Revisar si el recurso debe ser público; si no, retirarlo o restringirlo.",
        "DESCARTADO": "No hay recurso: es una página de error dinámica. Hacer que las rutas inexistentes "
                      "respondan 404 real para evitar el aviso.",
        "INDETERMINADO": "Repetir la comparación con una ruta aleatoria y su repetición, y revisar el árbol del "
                         "servidor.",
    },
    "Identificación de servicios": {
        "SUSTENTADO": "Confirmar que la versión identificada está soportada y actualizada; reducir el banner "
                      "(`ServerTokens Prod`, `server_tokens off`) si expone más de lo necesario.",
        "DESCARTADO": "La identificación no corresponde al servicio real. Registrar el servicio correcto (según "
                      "inventario) y no usar el dato del escáner para priorizar parches.",
        "INDETERMINADO": "Identificar el servicio con el inventario o con una sonda del protocolo real antes de "
                         "decidir.",
    },
}
# T1 afirma un atributo de la respuesta (R1): la acción no es sobre la operación sino sobre el anuncio.
ACCIONES_T1 = {
    "SUSTENTADO": "Ninguna sobre este aviso: el atributo se reproduce, pero no prueba que la operación funcione. "
                  "La acción depende de las afirmaciones T2 del mismo escenario.",
    "DESCARTADO": "Registrar que el escáner informó un atributo que la respuesta no tiene.",
    "INDETERMINADO": "Repetir la solicitud para obtener una respuesta comparable.",
}


def accion(familia, tipo, etiqueta):
    if tipo == "T1":
        return ACCIONES_T1[etiqueta]
    return ACCIONES.get(familia.FAMILIA, {}).get(etiqueta, "Sin acción definida para esta familia.")


def link(ruta, texto=None):
    return f"[{texto or PurePosixPath(ruta).name}](../{ruta})"


def celda(texto):
    return str(texto).replace("|", r"\|").replace("\n", " ")


def renglon(*celdas):
    return "| " + " | ".join(celda(c) for c in celdas) + " |"


def comando_de(reporte):
    """Línea `comando:` del .comando.txt hermano del reporte nativo (p. ej. nikto.comando.txt)."""
    ruta = RAIZ / reporte
    hermano = ruta.with_name(ruta.name.split(".")[0] + ".comando.txt")
    if not hermano.is_file():
        return None, None
    for linea in hermano.read_text(encoding="utf-8").splitlines():
        if linea.startswith("comando: "):
            return linea.removeprefix("comando: "), hermano.relative_to(RAIZ).as_posix()
    return None, hermano.relative_to(RAIZ).as_posix()


def nmap_del_escenario(carpeta, puerto):
    """Servicio y salida de scripts del nmap.xml del escenario, si existe (no verificado)."""
    ruta = carpeta / "nmap.xml"
    if not ruta.is_file():
        return None
    raiz = ET.parse(ruta).getroot()
    for port in raiz.iter("port"):
        if port.get("portid") == str(puerto):
            servicio = port.find("service")
            datos = servicio.attrib if servicio is not None else {}
            producto = " ".join(datos.get(k, "") for k in ("product", "version", "extrainfo")).strip()
            scripts = [(s.get("id"), s.get("output", "").strip()) for s in port.findall("script")]
            return {"ruta": ruta.relative_to(RAIZ).as_posix(), "nombre": datos.get("name", ""),
                    "producto": producto, "metodo": datos.get("method", ""), "scripts": scripts}
    return None


def sha256(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def familia_de(corrida):
    for familia in cargar_familias():
        if corrida in corridas(familia):
            return familia
    raise ValueError(f"ninguna familia cubre la corrida {corrida}")


def recolectar(corrida, escenario):
    observaciones = normalizar()
    propias = [o for o in observaciones if o["corrida"] == corrida and o["escenario"] == escenario]
    if not propias:
        raise ValueError(f"sin observaciones para {corrida} · {escenario}")
    familia = familia_de(corrida)
    evaluadas, _ = evaluar(familia, observaciones)
    adjudicadas = {(f["fila"]["reporte"], f["fila"]["ubicacion"]): f for f in evaluadas
                   if f["fila"]["corrida"] == corrida and f["fila"]["escenario"] == escenario}
    excluidas = {(o["reporte"], o["ubicacion"]): motivo for o, motivo in familia.excluidas(observaciones)
                 if o["corrida"] == corrida and o["escenario"] == escenario}
    return familia, propias, adjudicadas, excluidas, evaluadas


def generar(corrida, escenario):
    familia, propias, adjudicadas, excluidas, evaluadas = recolectar(corrida, escenario)
    modelo_json = m1_congelado.cargar()
    ruta_modelo = m1_congelado.RUTA.relative_to(RAIZ).as_posix()
    reservado = corrida in reservadas(familia)
    carpeta = RAIZ / "scans" / "evidencia" / corrida / escenario
    representantes = {id(f) for f in representativas(
        [f for f in evaluadas if f["tipo"] == "T2" and f["fila"]["corrida"] == corrida]).values()}

    yield f"# Reporte técnico: {escenario} · `{corrida}`"
    yield ""
    yield (f"Generado con `uv run python -B -m reports.generar {corrida} {escenario}`. Familia: **{familia.FAMILIA}**. "
           f"Evidencia: {link(carpeta.relative_to(RAIZ).as_posix() + '/', f'scans/evidencia/{corrida}/{escenario}/')}.")
    yield ""
    if reservado:
        yield (f"**Escenario reservado.** Se adquirió después de congelar M1 en {link(ruta_modelo, ruta_modelo)}: "
               "M1 no lo vio al entrenar, así que su confianza es una estimación fuera de muestra.")
    else:
        yield ("**Escenario de desarrollo.** M1 congelado se entrenó con estas unidades: su confianza **no** es una "
               "estimación fuera de muestra y solo se muestra como referencia.")
    yield ""
    yield "## Resumen"
    yield ""
    yield "| # | Hallazgo (literal) | Tipo | B0 | B1 | M1 congelado | Referencia |"
    yield "| --- | --- | :-: | --- | --- | --- | --- |"
    ordenadas = sorted(propias, key=lambda o: (o["reporte"], o["ubicacion"]))
    calculos = {}
    for n, obs in enumerate(ordenadas, 1):
        clave = (obs["reporte"], obs["ubicacion"])
        fila = adjudicadas.get(clave)
        if fila is None:
            yield renglon(n, obs["afirmacion"]["valor"], "—", "—", "—", "—", "No adjudicada")
            continue
        m1 = None
        if fila["tipo"] == "T2":
            vector = rasgos(familia.FAMILIA, fila, fila["b1"])
            m1 = (m1_congelado.probabilidad(modelo_json, vector), m1_congelado.decidir(modelo_json, vector))
        calculos[clave] = m1
        m1_texto = f"{m1[1]} (P={m1[0]:.2f})" if m1 else "no aplica (T1)"
        yield renglon(n, obs["afirmacion"]["valor"], fila["tipo"], fila["b0"], fila["b1"].estado, m1_texto,
                      fila["ref"]["etiqueta"])
    yield ""

    yield "## Servicio"
    yield ""
    primera = ordenadas[0]
    yield f"- **Activo:** `{primera['activo']}`, puerto `{primera['puerto']}/tcp`, servicio `{primera['servicio']}` " \
          f"(origen: {primera.get('origen_servicio', '—')})."
    nmap = nmap_del_escenario(carpeta, primera["puerto"])
    if nmap:
        yield (f"- **Producto según Nmap `-sV`:** {nmap['producto'] or '(no informado)'} "
               f"(método `{nmap['metodo']}`; {link(nmap['ruta'])}). Es lo que dice el escáner, no un dato verificado.")
        for nombre, salida in nmap["scripts"]:
            resumen = "; ".join(l.strip() for l in salida.splitlines() if l.strip())
            yield f"- **Nmap `{nombre}`:** {resumen}. No se adjudica: lee el mismo `Allow` que Nikto."
    yield ""

    for n, obs in enumerate(ordenadas, 1):
        clave = (obs["reporte"], obs["ubicacion"])
        fila = adjudicadas.get(clave)
        yield f"## Hallazgo {n}: {obs['herramienta']} `{obs.get('id_nikto') or obs.get('tipo_observacion')}`"
        yield ""
        yield "### Hallazgo"
        yield ""
        yield f"- **Texto literal:** «{obs['afirmacion']['valor']}»"
        if fila is None:
            yield f"- **No se adjudica:** {excluidas.get(clave, 'fuera de las familias adjudicadas.')}"
        else:
            yield f"- **Afirmación adjudicable:** {fila['texto']}"
            yield f"- **Tipo:** {fila['tipo']}; **unidad:** `{fila['unidad']}`; **grupo:** `{fila['grupo']}`" + \
                  (f"; **ligada a** `{fila['ligada_a']}` (no es una unidad propia, R4)." if fila["ligada_a"] else ".")
        yield ""
        yield "### Procedencia"
        yield ""
        comando, ruta_comando = comando_de(obs["reporte"])
        aviso = obs.get("evidencia", {}).get("aviso", {})
        yield f"- **Herramienta:** {obs['herramienta']}; **reporte nativo:** {link(obs['reporte'])}, ubicación `{obs['ubicacion']}`."
        if aviso:
            yield f"- **Registrado como:** `{aviso.get('method', '')} {aviso.get('url', '')}`, id `{aviso.get('id', '')}`."
        yield f"- **Fecha del escaneo (UTC):** {obs.get('fecha_utc', '—')}."
        if comando:
            yield f"- **Comando** ({link(ruta_comando)}): `{comando}`"
        yield ""
        if fila is None:
            continue
        ref, b1 = fila["ref"], fila["b1"]
        yield "### Comprobaciones"
        yield ""
        yield "Controles externos (los que usa B1, visibles para cualquier revisor):"
        yield ""
        yield f"- {b1.motivo} " + " · ".join(link(r) for r in b1.evidencia)
        yield ""
        yield ("Evidencia de la referencia: los mismos controles externos más los internos (configuración "
               "efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:")
        yield ""
        for ruta in [r for r in ref["evidencia"].split(" ; ") if r]:
            yield f"- {link(ruta, ruta)}"
        yield ""
        yield "### Confirmación empírica"
        yield ""
        # «MÉTODO <detalle corto> → resultado», p. ej. «GET del destino → 404» o «OPTIONS / → 204 con Allow: …».
        controles = re.findall(r"\b((?:PUT|GET|DELETE|MOVE|PROPFIND|OPTIONS)\b[^;.,|()→]{0,25}?→ [^;.|]+)",
                               ref["motivo"])
        if controles:
            for c in dict.fromkeys(controles):
                yield f"- Control `{c.split(' →')[0].strip()}` → **{c.split('→', 1)[1].strip()}**"
        for donde, estado in dict.fromkeys(re.findall(r"archivo (en el contenedor|previo): ([A-Z]+)", ref["motivo"])):
            yield f"- Archivo del centinela ({donde}) → **{estado}**"
        if not controles:
            yield "- Los controles y sus resultados están en la explicación técnica."
        yield f"- **Etiqueta de la referencia:** `{ref['etiqueta']}`."
        yield ""
        yield "### Confianza estimada de M1"
        yield ""
        m1 = calculos.get(clave)
        if m1 is None:
            yield "M1 solo decide afirmaciones T2; esta es T1 (atributo de la respuesta)."
        else:
            yield (f"P(SUSTENTADO) = **{m1[0]:.2f}** → `{m1[1]}` (umbral {modelo_json['umbral']}). "
                   "**Estimación estadística, no prueba:** sale de los coeficientes de "
                   f"{link(ruta_modelo)}, aprendidos de {modelo_json['entrenamiento']['unidades']} unidades de otros "
                   "escenarios. M1 no tiene abstención.")
            if id(fila) not in representantes:
                yield ""
                yield "Esta afirmación no es la representativa de su unidad: en las métricas cuenta la de clave menor."
        yield ""
        yield "### Decisión"
        yield ""
        yield "| Método | Decisión | Lectura |"
        yield "| --- | --- | --- |"
        yield renglon("B0 (aceptar todo)", fila["b0"], lectura(fila["b0"], ref["etiqueta"]))
        yield renglon("B1 (reglas externas)", b1.estado, lectura(b1.estado, ref["etiqueta"]))
        if m1:
            yield renglon("M1 congelado", m1[1], lectura(m1[1], ref["etiqueta"]))
        yield renglon("Referencia", ref["etiqueta"], "verdad del caso (controles internos)")
        yield ""
        yield "### Explicación técnica"
        yield ""
        yield ref["motivo"]
        yield ""
        yield "### Acciones recomendadas"
        yield ""
        yield accion(familia, fila["tipo"], ref["etiqueta"])
        yield ""

    yield "## Insumos"
    yield ""
    yield f"- **Modelo M1:** {link(ruta_modelo)} (sha256 `{sha256(m1_congelado.RUTA)[:16]}…`)."
    yield f"- **Referencia:** {link(dict(zip(corridas(familia), familia.REFERENCIAS))[corrida])}."
    yield f"- **Reglas de adjudicación:** {link('verification/reglas-adjudicacion.md')}."
    yield ""


def lectura(decision, etiqueta):
    if etiqueta == "INDETERMINADO":
        return "sin verdad conocida: lo correcto es abstenerse" if decision != "REVISAR" else "abstención correcta"
    if decision == "REVISAR":
        return "abstención"
    esperado = CONFIRMAR if etiqueta == "SUSTENTADO" else REFUTAR
    return "acierto" if decision == esperado else "error"


def escribir(corrida, escenario):
    destino = DESTINO / f"{corrida}-{escenario}.md"
    destino.write_text("\n".join(generar(corrida, escenario)) + "\n", encoding="utf-8")
    return destino


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("corrida")
    cli.add_argument("escenario")
    args = cli.parse_args()
    try:
        destino = escribir(args.corrida, args.escenario)
    except ValueError as error:
        sys.exit(str(error))
    print(destino.relative_to(RAIZ), file=sys.stderr)


if __name__ == "__main__":
    main()
