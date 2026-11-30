"""M1: regresión logística sobre rasgos externos, con un grupo afuera por vez (evaluación preliminar).

Uso: `uv run python -B -m ml.m1 > results/comparacion-m1.md`.
Hiperparámetros fijados de antemano: con 30 unidades no hay datos para ajustarlos.
"""

import time
from collections import defaultdict

from sklearn.linear_model import LogisticRegression

from ml import congelado as m1_congelado
from ml.dataset import SALIDA, construir
from ml.rasgos import COLUMNAS, RASGOS_B1, rasgos
from verification.baselines import CONFIRMAR, REFUTAR
from verification.comparar_familias import fmt, link, metricas, renglon, tabla_matriz, tabla_metricas

VARIANTES = {
    "M1": COLUMNAS,
    # Ablación: sin la decisión de B1, ¿queda algo que el modelo aprenda por su cuenta?
    "M1-sin-B1": tuple(c for c in COLUMNAS if c not in RASGOS_B1),
}
METODOS = ("B0", "B1", *VARIANTES)
UMBRAL = 0.5
PLIEGUES_ESPERADOS = 6
DIFICILES = {
    "S41·banner": "banner Apache falso; la sonda externa coincide con Nmap",
    "S46·banner": "banner Apache falso sobre OpenResty",
    "S45·etag-3-campos": "ETag con tamaño y mtime reales, sin inodo",
    "S36·reserva-con-token": "reserva con token por solicitud (Nginx)",
    "S38·reserva-con-token": "reserva con token por solicitud (Python)",
    "S43·nombre-por-tabla": "servicio mudo en 3306",
}


def modelo():
    return LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=0)


def matriz(filas, columnas):
    return [[float(f[c]) for c in columnas] for f in filas]


def objetivo(filas):
    return [int(f["etiqueta"] == "SUSTENTADO") for f in filas]


def pliegues(filas):
    """Pliegues de prueba: los grupos (familia × grupo) con ambas clases."""
    por_pliegue = defaultdict(list)
    for f in filas:
        por_pliegue[f["pliegue"]].append(f)
    mixtos = {p: fs for p, fs in sorted(por_pliegue.items()) if len({f["etiqueta"] for f in fs}) == 2}
    unaclase = sorted(set(por_pliegue) - set(mixtos))
    if len(mixtos) != PLIEGUES_ESPERADOS:
        raise ValueError(f"se esperaban {PLIEGUES_ESPERADOS} pliegues con ambas clases: {sorted(mixtos)}")
    return mixtos, unaclase


def validar(filas):
    """Decisiones fuera de muestra por unidad y tiempos por pliegue y variante."""
    mixtos, _ = pliegues(filas)
    decisiones, probabilidades, tiempos = defaultdict(dict), defaultdict(dict), {}
    for nombre_pliegue, prueba in mixtos.items():
        entrenamiento = [f for f in filas if f["pliegue"] != nombre_pliegue]
        assert not {f["unidad"] for f in prueba} & {f["unidad"] for f in entrenamiento}
        assert len(set(objetivo(entrenamiento))) == 2
        for variante, columnas in VARIANTES.items():
            inicio = time.perf_counter()
            clasificador = modelo().fit(matriz(entrenamiento, columnas), objetivo(entrenamiento))
            entrenado = time.perf_counter()
            proba = clasificador.predict_proba(matriz(prueba, columnas))[:, 1]
            fin = time.perf_counter()
            tiempos[nombre_pliegue, variante] = (entrenado - inicio, fin - entrenado)
            for f, p in zip(prueba, proba):
                probabilidades[f["unidad"]][variante] = float(p)
                decisiones[f["unidad"]][variante] = CONFIRMAR if p >= UMBRAL else REFUTAR
    return mixtos, decisiones, probabilidades, tiempos


def con_decisiones(prueba, decisiones):
    """Filas evaluadas con las decisiones de M1 agregadas, para reutilizar `metricas()`."""
    return [{**f["evaluada"], **{v.lower(): decisiones[f["unidad"]][v] for v in VARIANTES}} for f in prueba]


def decision_de(metodo, fila, decisiones):
    if metodo == "B0":
        return fila["evaluada"]["b0"]
    if metodo == "B1":
        return fila["evaluada"]["b1"].estado
    return decisiones.get(fila["unidad"], {}).get(metodo, "—")


def tiempo_rasgos(filas):
    inicio = time.perf_counter()
    for f in filas:
        rasgos(f["familia"], f["evaluada"], f["evaluada"]["b1"])
    return time.perf_counter() - inicio


def generar():
    filas = construir()
    mixtos, unaclase = pliegues(filas)
    mixtos, decisiones, probabilidades, tiempos = validar(filas)
    segundos_rasgos = tiempo_rasgos(filas)
    probadas = [f for fs in mixtos.values() for f in fs]
    n_desc = sum(f["etiqueta"] == "DESCARTADO" for f in filas)

    yield "# M1: evaluación preliminar frente a B0 y B1 (S28–S46)"
    yield ""
    yield (f"Generado con `uv run python -B -m ml.m1`. Dataset: {link(SALIDA)} ({len(filas)} unidades T2, "
           f"{len(filas) - n_desc} SUSTENTADO y {n_desc} DESCARTADO; una fila representativa por unidad, R4/R5). "
           "Comparación B0/B1 completa: [`comparacion-familias.md`](comparacion-familias.md).")
    yield ""
    yield "## Diseño"
    yield ""
    yield ("- **Modelo:** `LogisticRegression(class_weight=\"balanced\", C=1.0)` de scikit-learn. Decide "
           f"`CONFIRMAR` si P(SUSTENTADO) ≥ {UMBRAL} y `REFUTAR` en otro caso: nunca se abstiene. Los "
           "hiperparámetros se fijaron antes de ver resultados.")
    yield (f"- **Rasgos:** {len(COLUMNAS)} rasgos externos de [`ml/rasgos.py`](../ml/rasgos.py), los mismos "
           "controles archivados que lee B1. Ninguno identifica el escenario, el puerto, el grupo, la corrida "
           "ni usa la referencia (R8); `ml/test_m1.py` audita qué archivos se abren.")
    yield ("- **Ablación `M1-sin-B1`:** el mismo modelo sin la decisión de B1 como rasgo, para ver si aprende "
           "algo además de copiar la regla.")
    yield (f"- **Validación:** se deja afuera un grupo (familia × grupo) por vez. Solo se prueban los "
           f"{len(mixtos)} grupos con ambas clases ({len(probadas)} unidades). Los grupos de una sola clase "
           f"({', '.join(f'`{p}`' for p in unaclase)}) se usan siempre para entrenar y no tienen métrica de prueba.")
    yield ("- **Lectura:** B0 y B1 se calculan sobre las mismas unidades de prueba. `REVISAR` de B1 es "
           "abstención y suma a FN si el aviso era sustentado, como en `comparacion-familias.md`.")
    yield ""
    yield "## Métricas"
    yield ""
    conjuntos = [("Todos los pliegues", con_decisiones(probadas, decisiones))]
    yield from tabla_metricas(f"Agregado sobre las {len(probadas)} unidades de prueba", conjuntos, METODOS)
    yield from tabla_matriz(f"Matriz de errores sobre las {len(probadas)} unidades de prueba", conjuntos[0][1],
                            METODOS)
    yield from tabla_metricas("Por pliegue", [(p, con_decisiones(fs, decisiones)) for p, fs in mixtos.items()],
                              METODOS)
    yield "### Tiempo"
    yield ""
    yield (f"Calcular los rasgos de las {len(filas)} unidades lleva {segundos_rasgos * 1000:.1f} ms, una sola "
           "vez. El tiempo de B1 por familia está en `comparacion-familias.md`. Los tiempos cambian entre "
           "ejecuciones; el resto del archivo no.")
    yield ""
    yield "| Pliegue | Variante | Entrenamiento | Predicción |"
    yield "| --- | --- | ---: | ---: |"
    for (p, v), (entrenar, predecir) in tiempos.items():
        yield renglon(p, v, f"{entrenar * 1000:.1f} ms", f"{predecir * 1000:.2f} ms")
    yield ""
    yield "## Decisiones por unidad"
    yield ""
    yield "Los casos difíciles (errores y abstenciones de B1) se marcan con ⚑."
    yield ""
    yield "| Unidad | Pliegue | Etiqueta | B0 | B1 | M1 | P(S) M1 | M1-sin-B1 | P(S) sin B1 |"
    yield "| --- | --- | --- | --- | --- | --- | ---: | --- | ---: |"
    for f in sorted(filas, key=lambda f: (f["pliegue"], f["unidad"])):
        marca = " ⚑" if f["unidad"] in DIFICILES else ""
        p = probabilidades.get(f["unidad"], {})
        yield renglon(f["unidad"] + marca, f["pliegue"], f["etiqueta"],
                      *(decision_de(m, f, decisiones) for m in ("B0", "B1", "M1")), fmt(p.get("M1")),
                      decision_de("M1-sin-B1", f, decisiones), fmt(p.get("M1-sin-B1")))
    yield ""
    yield "### Casos difíciles"
    yield ""
    yield "| Unidad | Qué es | Etiqueta | B1 | M1 | M1-sin-B1 |"
    yield "| --- | --- | --- | --- | --- | --- |"
    por_unidad = {f["unidad"]: f for f in filas}
    for unidad, descripcion in DIFICILES.items():
        f = por_unidad[unidad]
        evaluado = unidad in decisiones
        yield renglon(unidad, descripcion, f["etiqueta"], decision_de("B1", f, decisiones),
                      *((decision_de(v, f, decisiones) if evaluado else "no se prueba (grupo de una clase)")
                        for v in VARIANTES))
    yield ""
    yield "## Coeficientes (modelo entrenado con las 30 unidades)"
    yield ""
    yield ("Solo descriptivo: muestra qué rasgos usa el modelo, no una estimación fuera de muestra. "
           "Un coeficiente positivo empuja hacia SUSTENTADO. Se omiten los rasgos que valen 0 en todas las unidades.")
    yield ""
    activos = [c for c in COLUMNAS if any(f[c] for f in filas)]
    columnas_variante = {v: [c for c in cols] for v, cols in VARIANTES.items()}
    coeficientes = {}
    for v, cols in columnas_variante.items():
        clasificador = modelo().fit(matriz(filas, cols), objetivo(filas))
        coeficientes[v] = dict(zip(cols, clasificador.coef_[0]))
    yield "| Rasgo | M1 | M1-sin-B1 |"
    yield "| --- | ---: | ---: |"
    for c in sorted(activos, key=lambda c: -abs(coeficientes["M1"][c])):
        yield renglon(f"`{c}`", fmt(coeficientes["M1"][c]),
                      fmt(coeficientes["M1-sin-B1"].get(c)))
    yield ""
    yield from limitaciones(filas, mixtos, unaclase, decisiones)
    yield from reservados()


def reservados():
    """M1 congelado (ml/modelo-m1.json) sobre las corridas reservadas, con INDETERMINADO incluido."""
    filas = construir(reservadas=True)
    modelo_json = m1_congelado.cargar()
    ruta = m1_congelado.RUTA.relative_to(m1_congelado.RAIZ).as_posix()
    yield "## Escenarios reservados: M1 congelado"
    yield ""
    yield (f"M1 se entrenó con las {modelo_json['entrenamiento']['unidades']} unidades de desarrollo y se guardó en "
           f"[`{ruta}`](../{ruta}) antes de adquirir estas corridas: el commit de ese archivo es anterior a la "
           "evidencia (`git log -- ml/modelo-m1.json scans/evidencia/`). Aquí no se reentrena: la "
           "probabilidad se calcula con los coeficientes del JSON.")
    yield ""
    yield ("P(SUSTENTADO) es una **estimación estadística** aprendida de otros escenarios, no una prueba. "
           "La confirmación empírica es la de la referencia (controles internos). Con INDETERMINADO no hay "
           "verdad conocida: lo correcto es abstenerse, y M1 no puede.")
    yield ""
    if not filas:
        yield "No hay corridas reservadas."
        yield ""
        return
    activos = [c for c in COLUMNAS if any(f[c] for f in filas)]
    yield "| Unidad | Pliegue | Referencia | B0 | B1 | M1 congelado | P(S) | Lectura | Rasgos ≠ 0 |"
    yield "| --- | --- | --- | --- | --- | --- | ---: | --- | --- |"
    for f in sorted(filas, key=lambda f: f["unidad"]):
        p = m1_congelado.probabilidad(modelo_json, f)
        m1 = m1_congelado.decidir(modelo_json, f)
        etiqueta = f["etiqueta"]
        if etiqueta == "INDETERMINADO":
            lectura = "sin verdad conocida; B1 se abstiene y M1 decide igual"
        else:
            esperado = CONFIRMAR if etiqueta == "SUSTENTADO" else REFUTAR
            lectura = "acierto" if m1 == esperado else "error"
        rasgos_activos = " ".join(f"`{c}`" for c in activos if f[c])
        yield renglon(f["unidad"], f["pliegue"], etiqueta, f["evaluada"]["b0"], f["evaluada"]["b1"].estado,
                      m1, fmt(p), lectura, rasgos_activos)
    yield ""
    sin_ver = [c for c in activos if any(f[c] for f in filas) and modelo_json["coeficientes"][c] == 0]
    if sin_ver:
        yield ("- **Rasgos que el modelo nunca vio encendidos** (coeficiente 0, no aportan nada): "
               + ", ".join(f"`{c}`" for c in sin_ver) + ". El caso es nuevo para M1 justo en lo que lo distingue.")
        yield ""


def limitaciones(filas, mixtos, unaclase, decisiones):
    yield "## Limitaciones (evaluación preliminar)"
    yield ""
    yield (f"- **Pocos datos:** {len(filas)} unidades y {len(mixtos)} pliegues de prueba de "
           f"{min(map(len, mixtos.values()))} a {max(map(len, mixtos.values()))} unidades. Un acierto o un error "
           "cambia mucho las métricas de un pliegue; no hay intervalo de confianza que tenga sentido.")
    yield ("- **Réplicas:** r02 repite r01 en Debian. Una réplica cae en la misma unidad y no agrega grupos "
           "independientes; S45 y S46 solo existen en r02.")
    yield (f"- **Grupos sin prueba:** {', '.join(f'`{p}`' for p in unaclase)} tienen una sola clase; "
           "sus unidades solo entrenan.")
    vectores = defaultdict(list)
    for f in filas:
        vectores[tuple(f[c] for c in COLUMNAS)].append(f)
    conflictos = [fs for fs in vectores.values() if len({f["etiqueta"] for f in fs}) == 2]
    if conflictos:
        yield ("- **Vectores idénticos con etiqueta distinta:** con los atributos medidos, estas unidades "
               "tienen la misma representación. M1 no puede distinguirlas a partir de esos vectores:")
        for fs in conflictos:
            yield "  - " + "; ".join(f"{f['unidad']} ({f['etiqueta']})" for f in sorted(fs, key=lambda f: f["unidad"]))
    rescatadas = [f for fs in mixtos.values() for f in fs
                  if f["evaluada"]["b1"].estado == "REVISAR" and decisiones[f["unidad"]]["M1"] != "REVISAR"]
    if rescatadas:
        yield ("- **Abstenciones de B1 que M1 decide:** M1 nunca se abstiene, así que convierte `b1_revisar` en "
               "una decisión aprendida de otras unidades. Si esas unidades son de otra familia, la decisión se "
               "apoya en una correlación entre familias y no en el caso:")
        for f in rescatadas:
            iguales = [g for g in filas if g["pliegue"] != f["pliegue"] and g["b1_revisar"]]
            detalle = ", ".join(f"{g['unidad']} ({g['pliegue']}, {g['etiqueta']})" for g in iguales) or "ninguna"
            yield (f"  - {f['unidad']} ({f['etiqueta']}) → M1 {decisiones[f['unidad']]['M1']}. En entrenamiento, "
                   f"`b1_revisar` aparece en: {detalle}.")
    yield ""


def main():
    print("\n".join(generar()))


if __name__ == "__main__":
    main()
