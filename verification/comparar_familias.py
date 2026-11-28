"""Compara B0 y B1 con la referencia en las familias de verification/familias/.

Uso, desde la raíz del repositorio:

    python3 -B -m verification.comparar_familias > results/comparacion-familias.md

Aplica las reglas de verification/reglas-adjudicacion.md: separa T1 de T2 (R1), cuenta
por unidad mecanismo × escenario (R5) y no usa las afirmaciones ligadas como unidades
propias (R4). Las etiquetas se leen recién después de decidir B0 y B1.
"""

import importlib
import time
from collections import Counter, defaultdict
from pathlib import PurePosixPath

from parser.normalizar import normalizar
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR

MODULOS = ("metodos_http", "etag_inodos", "soft404_dinamico", "identificacion_servicios")
DETALLE_MAXIMO = 60  # por encima, la tabla de detalle muestra una muestra fija por unidad
MUESTRA_POR_UNIDAD = 3


def corridas(familia):
    return tuple(getattr(familia, "CORRIDAS", None) or (familia.CORRIDA,))


def reservadas(familia):
    """Corridas adquiridas después de congelar M1 (Actividad 8): fuera de las métricas de desarrollo."""
    return tuple(getattr(familia, "RESERVADAS", ()))


def de_desarrollo(familia, filas):
    return [f for f in filas if f["fila"]["corrida"] not in reservadas(familia)]


def referencias_csv(familia):
    rutas = familia.REFERENCIAS
    return (rutas,) if isinstance(rutas, str) else tuple(rutas)


def cargar_familias():
    return [importlib.import_module(f"verification.familias.{nombre}") for nombre in MODULOS]


def resultado(decision, etiqueta):
    if decision == REVISAR:
        return "Abstención"
    if etiqueta == "INDETERMINADO":
        return "No adjudicable"
    esperado = CONFIRMAR if etiqueta == "SUSTENTADO" else REFUTAR
    return "Acierto" if decision == esperado else "Error"


def evaluar(familia, observaciones):
    """Decide B0 y B1 sin mirar la referencia; después cruza con el CSV."""
    afirmaciones = list(familia.afirmaciones(observaciones))
    claves = [a["clave"] for a in afirmaciones]
    if len(set(claves)) != len(claves):
        raise ValueError(f"{familia.FAMILIA}: claves repetidas")
    inicio = time.perf_counter()
    decisiones = [(a, CONFIRMAR, familia.b1(a["fila"])) for a in afirmaciones]
    segundos_b1 = time.perf_counter() - inicio

    referencia = familia.referencias()
    if set(referencia) != set(claves):
        faltan, sobran = set(claves) - set(referencia), set(referencia) - set(claves)
        raise ValueError(f"{familia.FAMILIA}: referencia desalineada; faltan {sorted(faltan)[:3]}, "
                         f"sobran {sorted(sobran)[:3]}")
    filas = []
    for afirmacion, b0, b1 in decisiones:
        ref = referencia[afirmacion["clave"]]
        if ref["reporte"] != afirmacion["fila"]["reporte"] or ref["ubicacion"] != afirmacion["fila"]["ubicacion"]:
            raise ValueError(f"{familia.FAMILIA}: la referencia no apunta al mismo aviso: {afirmacion['clave']}")
        filas.append({**afirmacion, "b0": b0, "b1": b1, "ref": ref})
    return filas, segundos_b1


def representativas(filas):
    """Una fila por unidad (R5): la de clave menor entre las no ligadas (R4)."""
    unidades = defaultdict(list)
    for fila in filas:
        if not fila["ligada_a"]:
            unidades[fila["unidad"]].append(fila)
    return {unidad: min(grupo, key=lambda f: f["clave"]) for unidad, grupo in sorted(unidades.items())}


def metricas(filas, baseline):
    """Precisión, recall, F1, FP, FN y abstención sobre filas adjudicadas (sin INDETERMINADO)."""
    vp = fp = fn = vn = abstenciones = 0
    for fila in filas:
        # B0 → fila["b0"]; B1 → Decision en fila["b1"]; otros métodos (M1) → fila[nombre en minúsculas].
        decision = decision_de(fila, baseline)
        etiqueta = fila["ref"]["etiqueta"]
        if etiqueta == "INDETERMINADO":
            continue
        if decision == REVISAR:
            abstenciones += 1
            fn += etiqueta == "SUSTENTADO"
            continue
        if decision == CONFIRMAR:
            vp += etiqueta == "SUSTENTADO"
            fp += etiqueta == "DESCARTADO"
        else:
            fn += etiqueta == "SUSTENTADO"
            vn += etiqueta == "DESCARTADO"
    precision = vp / (vp + fp) if vp + fp else None
    recall = vp / (vp + fn) if vp + fn else None
    f1 = 2 * precision * recall / (precision + recall) if precision and recall else None
    adjudicadas = sum(f["ref"]["etiqueta"] != "INDETERMINADO" for f in filas)
    return {
        "n": adjudicadas, "vp": vp, "fp": fp, "fn": fn, "vn": vn, "abstencion": abstenciones,
        "precision": precision, "recall": recall, "f1": f1,
        "frac_abstencion": abstenciones / adjudicadas if adjudicadas else None,
    }


def decision_de(fila, metodo):
    return fila["b1"].estado if metodo == "B1" else fila[metodo.lower()]


def matriz_errores(filas, metodo):
    """Conteos referencia × decisión sobre filas adjudicadas (sin INDETERMINADO)."""
    conteos = Counter()
    for fila in filas:
        etiqueta = fila["ref"]["etiqueta"]
        if etiqueta != "INDETERMINADO":
            conteos[etiqueta, decision_de(fila, metodo)] += 1
    return conteos


def tabla_matriz(titulo, filas, metodos=("B0", "B1")):
    """Matriz de errores por método: filas = referencia, columnas = decisión."""
    yield f"### {titulo}"
    yield ""
    yield ("Filas: etiqueta de referencia. Columnas: decisión del método. "
           "SUSTENTADO × CONFIRMAR = VP; SUSTENTADO × REFUTAR = FN; SUSTENTADO × REVISAR = FN por abstención "
           "(el aviso real queda sin confirmar); DESCARTADO × CONFIRMAR = FP; DESCARTADO × REFUTAR = VN; "
           "DESCARTADO × REVISAR = abstención sin error, que solo cuesta una revisión manual.")
    yield ""
    yield "| Método | Referencia | CONFIRMAR | REFUTAR | REVISAR | Total |"
    yield "| --- | --- | ---: | ---: | ---: | ---: |"
    for metodo in metodos:
        conteos = matriz_errores(filas, metodo)
        for etiqueta in ("SUSTENTADO", "DESCARTADO"):
            celdas = [conteos[etiqueta, d] for d in (CONFIRMAR, REFUTAR, REVISAR)]
            yield renglon(metodo, etiqueta, *celdas, sum(celdas))
    yield ""


def fmt(valor):
    return "—" if valor is None else f"{valor:.2f}"


def celda(texto):
    return str(texto).replace("|", r"\|").replace("\n", " ")


def renglon(*celdas):
    return "| " + " | ".join(celda(c) for c in celdas) + " |"


def link(ruta, texto=None):
    return f"[{texto or PurePosixPath(ruta).name}](../{ruta})"


def tabla_metricas(titulo, conjuntos, baselines=("B0", "B1")):
    yield f"### {titulo}"
    yield ""
    yield "| Conjunto | Baseline | n | VP | FP | FN | VN | Abst. | Precisión | Recall | F1 | Fracción abst. |"
    yield "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    for nombre, filas in conjuntos:
        for baseline in baselines:
            m = metricas(filas, baseline)
            yield renglon(nombre, baseline, m["n"], m["vp"], m["fp"], m["fn"], m["vn"], m["abstencion"],
                          fmt(m["precision"]), fmt(m["recall"]), fmt(m["f1"]), fmt(m["frac_abstencion"]))
    yield ""


def generar():
    observaciones = normalizar()
    familias = cargar_familias()
    evaluadas = []
    for familia in familias:
        filas, segundos = evaluar(familia, observaciones)
        evaluadas.append((familia, filas, segundos))

    yield "# Comparación B0/B1 en las familias con avisos refutables (S28–S48)"
    yield ""
    yield "Generado con `python3 -B -m verification.comparar_familias`. Reglas de lectura: " \
          "[`reglas-adjudicacion.md`](../verification/reglas-adjudicacion.md). La comparación de S01–S27 " \
          "sigue en [`comparacion-b0-b1.md`](comparacion-b0-b1.md)."
    yield ""
    yield ("B0 acepta todo aviso. B1 aplica reglas técnicas explícitas con evidencia visible desde afuera; "
           "`REVISAR` es abstención y se cuenta como no confirmado (suma a FN si el aviso era sustentado). "
           "Las métricas por **unidad** (mecanismo × escenario, una fila representativa no ligada) son las "
           "que deben leerse: las métricas por afirmación repiten casos dependientes y se muestran solo "
           "como descripción. Ninguna cifra compara M1.")
    yield ""
    yield ("Todas las cifras parten de los avisos: un problema presente que el escáner no reportó no aparece "
           "aquí. La detección frente a las condiciones sembradas está en [`omisiones.md`](omisiones.md).")
    yield ""
    reservadas_todas = sorted({c for familia, _, _ in evaluadas for c in reservadas(familia)})
    yield ("Las métricas de las secciones «Métricas» y «Unidades» son de **desarrollo**: excluyen las corridas "
           "reservadas (" + ", ".join(f"`{c}`" for c in reservadas_todas) + "), adquiridas después de congelar "
           "M1. Esas corridas se leen aparte en «Escenarios reservados». Las afirmaciones `INDETERMINADO` no "
           "entran en ninguna métrica y se listan en su propia sección.")
    yield ""
    yield "| Familia | Evidencia de B1 | Relación con la referencia | Tiempo B1 |"
    yield "| --- | --- | --- | ---: |"
    for familia, filas, segundos in evaluadas:
        yield renglon(familia.FAMILIA, familia.B1_REGLA, familia.B1_RELACION, f"{segundos * 1000:.1f} ms")
    yield ""

    completas = evaluadas
    evaluadas = [(familia, de_desarrollo(familia, filas), segundos) for familia, filas, segundos in completas]
    todas = [f for _, filas, _ in evaluadas for f in filas]
    unidades_t2 = [f for _, filas, _ in evaluadas for f in representativas([x for x in filas if x["tipo"] == "T2"]).values()]
    unidades_t1 = [f for _, filas, _ in evaluadas for f in representativas([x for x in filas if x["tipo"] == "T1"]).values()]
    yield "## Métricas"
    yield ""
    yield from tabla_metricas("Por unidad (lectura principal)", [("T2", unidades_t2), ("T1", unidades_t1)])
    yield from tabla_matriz(f"Matriz de errores por unidad T2 ({len(unidades_t2)} unidades)", unidades_t2)
    por_familia = []
    for familia, filas, _ in evaluadas:
        rep = list(representativas([x for x in filas if x["tipo"] == "T2"]).values())
        por_familia.append((familia.FAMILIA, rep))
    yield from tabla_metricas("Por unidad T2 y familia", por_familia)
    por_corrida = []
    for familia, filas, _ in evaluadas:
        for corrida in corridas(familia):
            if corrida in reservadas(familia):
                continue
            rep = list(representativas([x for x in filas if x["tipo"] == "T2"
                                        and x["fila"]["corrida"] == corrida]).values())
            por_corrida.append((corrida, rep))
    yield from tabla_metricas("Por unidad T2 y corrida (r02 replica r01 en Debian; no suma grupos)", por_corrida)
    yield from tabla_metricas("Por afirmación (descriptivo, casos dependientes)",
                              [("T2", [f for f in todas if f["tipo"] == "T2"]),
                               ("T1", [f for f in todas if f["tipo"] == "T1"])])

    yield "## Unidades"
    yield ""
    yield "| Familia | Grupo | Unidad | Tipo | Afirmaciones (ligadas) | Referencia | B0 | B1 |"
    yield "| --- | --- | --- | :-: | ---: | --- | --- | --- |"
    for familia, filas, _ in evaluadas:
        por_unidad = defaultdict(list)
        for fila in filas:
            por_unidad[(fila["grupo"], fila["unidad"], fila["tipo"])].append(fila)
        for (grupo, unidad, tipo), grupo_filas in sorted(por_unidad.items()):
            ligadas = sum(bool(f["ligada_a"]) for f in grupo_filas)
            ref = Counter(f["ref"]["etiqueta"] for f in grupo_filas)
            b0 = Counter(resultado(f["b0"], f["ref"]["etiqueta"]) for f in grupo_filas)
            b1 = Counter(resultado(f["b1"].estado, f["ref"]["etiqueta"]) for f in grupo_filas)
            texto = lambda c: ", ".join(f"{k} {v}" for k, v in sorted(c.items()))
            yield renglon(familia.FAMILIA, grupo, unidad, tipo, f"{len(grupo_filas)} ({ligadas})",
                          texto(ref), texto(b0), texto(b1))
    yield ""
    yield from seccion_reservadas(completas)
    yield from seccion_indeterminadas(completas)

    for familia, filas, _ in completas:
        yield f"## {familia.FAMILIA}"
        yield ""
        if len(filas) > DETALLE_MAXIMO:
            vistas = defaultdict(int)
            muestra = []
            for fila in sorted(filas, key=lambda f: f["clave"]):
                if vistas[fila["unidad"]] < MUESTRA_POR_UNIDAD:
                    vistas[fila["unidad"]] += 1
                    muestra.append(fila)
            yield (f"{len(filas)} afirmaciones; se muestran las {MUESTRA_POR_UNIDAD} primeras por unidad "
                   f"(orden de clave). El detalle completo está en "
                   + ", ".join(f"`{r}`" for r in referencias_csv(familia)) + ".")
            yield ""
            filas = muestra
        yield "| Caso | Afirmación adjudicable | Tipo | Fuente | B0 | B1 | Referencia |"
        yield "| --- | --- | :-: | --- | --- | --- | --- |"
        for fila in sorted(filas, key=lambda f: f["clave"]):
            obs, ref, b1 = fila["fila"], fila["ref"], fila["b1"]
            caso = obs["escenario"] + (f" · ligada a `{fila['ligada_a']}`" if fila["ligada_a"] else "")
            b1_ev = " · ".join(link(r) for r in b1.evidencia)
            ref_ev = " · ".join(link(r) for r in ref["evidencia"].split(" ; ") if r)
            yield renglon(
                caso, fila["texto"], fila["tipo"], f"{link(obs['reporte'])} `{obs['ubicacion']}`",
                f"{fila['b0']} · {resultado(fila['b0'], ref['etiqueta']).lower()}",
                f"{b1.estado} · {resultado(b1.estado, ref['etiqueta']).lower()}. {b1.motivo} {b1_ev}".rstrip(),
                f"{ref['etiqueta']}. {ref['motivo']} {ref_ev}".rstrip(),
            )
        excluidas = list(familia.excluidas(observaciones))
        if excluidas:
            motivos = Counter(motivo for _, motivo in excluidas)
            yield ""
            yield "No adjudicadas: " + "; ".join(f"{n} × {m}" for m, n in sorted(motivos.items())) + "."
        yield ""


def seccion_reservadas(evaluadas):
    """B0 y B1 sobre las corridas reservadas, por unidad; INDETERMINADO se muestra sin puntuar."""
    con_reserva = [(familia, [f for f in filas if f["fila"]["corrida"] in reservadas(familia)])
                   for familia, filas, _ in evaluadas if reservadas(familia)]
    if not con_reserva:
        return
    yield "## Escenarios reservados"
    yield ""
    yield ("Adquiridos después de congelar M1 (`ml/modelo-m1.json`), para el reporte de la Actividad 8. B0 y B1 "
           "no se entrenan, así que su lectura es la misma que en desarrollo; la de M1 congelado está en "
           "[`comparacion-m1.md`](comparacion-m1.md). Las cifras son de muy pocas unidades y solo ilustran.")
    yield ""
    unidades = [f for _, filas in con_reserva
                for f in representativas([x for x in filas if x["tipo"] == "T2"]).values()]
    yield from tabla_metricas("Por unidad T2 adjudicada", [("Reservados", unidades)])
    yield "| Familia | Corrida | Unidad | Tipo | Referencia | B0 | B1 |"
    yield "| --- | --- | --- | :-: | --- | --- | --- |"
    for familia, filas in con_reserva:
        for tipo in ("T1", "T2"):
            for unidad, f in representativas([x for x in filas if x["tipo"] == tipo]).items():
                etiqueta = f["ref"]["etiqueta"]
                yield renglon(familia.FAMILIA, f["fila"]["corrida"], unidad, tipo, etiqueta,
                              f"{f['b0']} · {resultado(f['b0'], etiqueta).lower()}",
                              f"{f['b1'].estado} · {resultado(f['b1'].estado, etiqueta).lower()}")
    yield ""


def seccion_indeterminadas(evaluadas):
    """Afirmaciones sin verdad conocida: qué haría cada método (R7: nunca cuentan como negativo)."""
    filas = [f for _, fs, _ in evaluadas for f in fs if f["ref"]["etiqueta"] == "INDETERMINADO"]
    yield "## Afirmaciones INDETERMINADO"
    yield ""
    if not filas:
        yield "Ninguna en estas familias."
        yield ""
        return
    revisar = sum(f["b1"].estado == REVISAR for f in filas)
    yield (f"{len(filas)} afirmaciones sin verdad conocida, fuera de toda métrica (R7). Lo correcto es "
           f"abstenerse: B0 confirma las {len(filas)} y B1 se abstiene en {revisar}. M1 no tiene abstención y "
           "decide igual; su decisión está en [`comparacion-m1.md`](comparacion-m1.md).")
    yield ""
    yield "| Afirmación | Unidad | Tipo | B0 | B1 | Motivo de la referencia |"
    yield "| --- | --- | :-: | --- | --- | --- |"
    for f in sorted(filas, key=lambda f: f["clave"]):
        ligada = " (ligada)" if f["ligada_a"] else ""
        yield renglon(f"`{f['clave']}`{ligada}", f["unidad"], f["tipo"], f["b0"],
                      f"{f['b1'].estado}. {f['b1'].motivo}", f["ref"]["motivo"])
    yield ""


if __name__ == "__main__":
    print("\n".join(generar()))
