"""Gráficos de la comparación experimental (Actividad 7).

Uso: `uv run --locked python -B -m ml.graficos` escribe `results/graficos/*.svg`
y `results/graficos.md`. Las leyendas tienen posición fija y los SVG se guardan sin fecha
ni identificadores aleatorios.
"""

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ml import congelado as m1_congelado  # noqa: E402
from ml.dataset import construir  # noqa: E402
from ml.m1 import METODOS, UMBRAL, con_decisiones, validar  # noqa: E402
from parser.normalizar import normalizar  # noqa: E402
from verification import omisiones  # noqa: E402
from verification.baselines import CONFIRMAR, REFUTAR, REVISAR  # noqa: E402
from verification.comparar_familias import (cargar_familias, de_desarrollo, evaluar, matriz_errores,  # noqa: E402
                                           metricas, representativas)

RAIZ = Path(__file__).resolve().parent.parent
DIRECTORIO = RAIZ / "results" / "graficos"
INDICE = RAIZ / "results" / "graficos.md"

COLOR_METODO = {"B0": "#9e9e9e", "B1": "#1f77b4", "M1": "#ff7f0e", "M1-sin-B1": "#ffbb78"}
COLOR_DECISION = {CONFIRMAR: "#4c72b0", REFUTAR: "#dd8452", REVISAR: "#bdbdbd"}
COLOR_ETIQUETA = {"SUSTENTADO": "#2ca02c", "DESCARTADO": "#d62728", "INDETERMINADO": "#7f7f7f"}

plt.rcParams.update({
    "svg.hashsalt": "sor2-tp-final",
    "svg.fonttype": "none",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def guardar(figura, nombre, directorio):
    directorio.mkdir(parents=True, exist_ok=True)
    figura.tight_layout()
    figura.savefig(directorio / nombre, format="svg", metadata={"Date": None, "Creator": None})
    plt.close(figura)
    return f"graficos/{nombre}"


def grafico_metricas(prueba, directorio):
    """Precisión, recall, F1 y abstención de cada método sobre las mismas unidades de prueba."""
    nombres = ("precision", "recall", "f1", "frac_abstencion")
    rotulos = ("Precisión", "Recall", "F1", "Fracción abst.")
    valores = {m: metricas(prueba, m) for m in METODOS}
    figura, eje = plt.subplots(figsize=(8, 4))
    ancho = 0.8 / len(METODOS)
    for i, metodo in enumerate(METODOS):
        alturas = [valores[metodo][n] or 0 for n in nombres]
        xs = [j + (i - (len(METODOS) - 1) / 2) * ancho for j in range(len(nombres))]
        barras = eje.bar(xs, alturas, ancho, label=metodo, color=COLOR_METODO[metodo])
        eje.bar_label(barras, labels=[f"{a:.2f}" for a in alturas], fontsize=7, padding=1)
    eje.set_xticks(range(len(nombres)), rotulos)
    eje.set_ylim(0, 1.12)
    eje.set_title(f"B0, B1 y M1 sobre las mismas {len(prueba)} unidades de prueba (un grupo afuera por vez)")
    eje.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.08), frameon=False)
    return guardar(figura, "metricas-m1.svg", directorio), valores


def grafico_matriz(prueba, directorio):
    """Matriz de errores como barras apiladas: cada fila es método × etiqueta de referencia."""
    figura, ejes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    conteos = {m: matriz_errores(prueba, m) for m in METODOS}
    for eje, etiqueta in zip(ejes, ("SUSTENTADO", "DESCARTADO")):
        izquierda = [0] * len(METODOS)
        for decision in (CONFIRMAR, REFUTAR, REVISAR):
            anchos = [conteos[m][etiqueta, decision] for m in METODOS]
            barras = eje.barh(METODOS, anchos, left=izquierda, color=COLOR_DECISION[decision], label=decision)
            eje.bar_label(barras, labels=[str(a) if a else "" for a in anchos], label_type="center", fontsize=8)
            izquierda = [a + b for a, b in zip(izquierda, anchos)]
        tipo = "CONFIRMAR = VP\nREFUTAR o REVISAR = FN" if etiqueta == "SUSTENTADO" else \
            "CONFIRMAR = FP · REFUTAR = VN\nREVISAR = abstención sin error"
        eje.set_title(f"Referencia {etiqueta}\n{tipo}", fontsize=9)
        eje.invert_yaxis()
        eje.set_xlabel("unidades")
    ejes[0].legend(ncol=3, loc="upper center", bbox_to_anchor=(1.05, -0.25), frameon=False)
    return guardar(figura, "matriz-errores.svg", directorio), conteos


def grafico_probabilidades(probadas, probabilidades, reservadas, modelo_json, directorio):
    """P(SUSTENTADO) fuera de muestra por unidad, más M1 congelado sobre las reservadas."""
    puntos = [(f["unidad"], probabilidades[f["unidad"]]["M1"], f["etiqueta"], False) for f in probadas]
    puntos += [(f["unidad"], m1_congelado.probabilidad(modelo_json, f), f["etiqueta"], True) for f in reservadas]
    puntos.sort(key=lambda p: (p[3], p[1]))
    figura, eje = plt.subplots(figsize=(8, 0.26 * len(puntos) + 1.2))
    for y, (unidad, p, etiqueta, reservada) in enumerate(puntos):
        eje.scatter(p, y, color=COLOR_ETIQUETA[etiqueta], marker="D" if reservada else "o", s=36, zorder=3)
    eje.axvline(UMBRAL, color="black", linestyle="--", linewidth=1)
    eje.text(UMBRAL + 0.01, len(puntos) - 0.5, f"umbral {UMBRAL}", fontsize=8, va="top")
    eje.set_yticks(range(len(puntos)), [u + (" (reservada)" if r else "") for u, _, _, r in puntos], fontsize=7)
    eje.set_xlim(0, 1)
    eje.set_xlabel("P(SUSTENTADO) estimada por M1 · a la derecha del umbral confirma, a la izquierda refuta")
    eje.set_title("Confianza de M1 por unidad (color = etiqueta de referencia)")
    for etiqueta, color in COLOR_ETIQUETA.items():
        eje.scatter([], [], color=color, label=etiqueta)
    eje.scatter([], [], color="white", edgecolor="black", marker="o", label="fuera de muestra")
    eje.scatter([], [], color="white", edgecolor="black", marker="D", label="M1 congelado (r03)")
    eje.legend(fontsize=7, loc="lower right")
    eje.grid(axis="x", alpha=0.3)
    return guardar(figura, "probabilidades-m1.svg", directorio), puntos


def unidades_por_familia():
    observaciones = normalizar()
    resultado = {}
    for familia in cargar_familias():
        filas = de_desarrollo(familia, evaluar(familia, observaciones)[0])
        resultado[familia.FAMILIA] = list(representativas([f for f in filas if f["tipo"] == "T2"]).values())
    return resultado


def grafico_familias(por_familia, directorio):
    """Precisión y abstención de B0 y B1 por familia (unidades T2 de desarrollo)."""
    nombres = list(por_familia)
    abreviado = {"Métodos HTTP": "Métodos\nHTTP", "ETag con inodo": "ETag con\ninodo",
                 "Recursos reportados (soft-404 dinámico)": "Soft-404\ndinámico",
                 "Identificación de servicios": "Identificación\nde servicios"}
    cortos = [abreviado.get(n, n) for n in nombres]
    valores = {(n, b): metricas(por_familia[n], b) for n in nombres for b in ("B0", "B1")}
    figura, ejes = plt.subplots(1, 2, figsize=(10, 4))
    for eje, clave, titulo in ((ejes[0], "precision", "Precisión"), (ejes[1], "frac_abstencion", "Fracción de abstención")):
        for i, baseline in enumerate(("B0", "B1")):
            alturas = [valores[n, baseline][clave] or 0 for n in nombres]
            xs = [j + (i - 0.5) * 0.38 for j in range(len(nombres))]
            barras = eje.bar(xs, alturas, 0.38, label=baseline, color=COLOR_METODO[baseline])
            eje.bar_label(barras, labels=[f"{a:.2f}" for a in alturas], fontsize=7, padding=1)
        eje.set_xticks(range(len(nombres)), [f"{c}\n(n={len(por_familia[n])})" for c, n in zip(cortos, nombres)],
                       fontsize=8)
        eje.set_ylim(0, 1.12)
        eje.set_title(titulo)
    ejes[0].legend(loc="upper center", frameon=False)
    recall_total = all(valores[k]["recall"] == 1 for k in valores)
    figura.suptitle("B0 y B1 por familia (unidades T2 de desarrollo)"
                    + (": recall de verificación = 1,00 en todas" if recall_total else ""),
                    fontsize=10)
    return guardar(figura, "familias-b0-b1.svg", directorio), valores


def grafico_deteccion(directorio):
    """Detección del escáner frente a las condiciones sembradas, por tanda."""
    filas = [f for f in omisiones.evaluar() if omisiones.en_universo(f)]
    por_tanda = defaultdict(list)
    for f in filas:
        por_tanda[f["tanda"]].append(f)
    tandas = list(por_tanda)
    categorias = ((("si", True), "Presente y reportado (VP)", "#2ca02c"),
                  (("si", False), "Presente sin aviso (omisión)", "#000000"),
                  (("no", True), "Ausente y reportado (aviso falso)", "#d62728"),
                  (("no", False), "Ausente sin aviso (VN)", "#c7e9c0"))
    figura, eje = plt.subplots(figsize=(8, 3.4))
    izquierda = [0] * len(tandas)
    for clave, rotulo, color in categorias:
        anchos = [omisiones.conteos(por_tanda[t])[clave] for t in tandas]
        barras = eje.barh([t.replace(" (soft-404 dinámico)", " (soft-404)") for t in tandas], anchos,
                          left=izquierda, color=color, label=rotulo)
        eje.bar_label(barras, labels=[str(a) if a else "" for a in anchos], label_type="center", fontsize=8)
        izquierda = [a + b for a, b in zip(izquierda, anchos)]
    eje.invert_yaxis()
    eje.set_xlabel("escenarios")
    eje.set_title("Detección del escáner frente a las condiciones sembradas")
    eje.legend(fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.4, -0.2), frameon=False)
    return guardar(figura, "deteccion.svg", directorio), omisiones.conteos(filas)


def generar(directorio=DIRECTORIO):
    filas = construir()
    mixtos, decisiones, probabilidades, _ = validar(filas)
    probadas = [f for fs in mixtos.values() for f in fs]
    prueba = con_decisiones(probadas, decisiones)
    reservadas = construir(reservadas=True)
    modelo_json = m1_congelado.cargar()

    ruta_metricas, valores = grafico_metricas(prueba, directorio)
    ruta_matriz, conteos = grafico_matriz(prueba, directorio)
    ruta_prob, puntos = grafico_probabilidades(probadas, probabilidades, reservadas, modelo_json, directorio)
    ruta_familias, por_familia = grafico_familias(unidades_por_familia(), directorio)
    ruta_deteccion, deteccion = grafico_deteccion(directorio)

    m1, b1 = valores["M1"], valores["B1"]
    errores_m1 = [(u, p, e) for u, p, e, r in puntos if not r
                  and (p >= UMBRAL) != (e == "SUSTENTADO")]
    cerca = [u for u, p, _, r in puntos if not r and abs(p - UMBRAL) < 0.1]

    yield "# Gráficos de la comparación experimental"
    yield ""
    yield ("Generado con `uv run --locked python -B -m ml.graficos`. Los datos son los mismos de "
           "[`comparacion-m1.md`](comparacion-m1.md), [`comparacion-familias.md`](comparacion-familias.md) y "
           "[`omisiones.md`](omisiones.md); aquí solo se dibujan. Con tan pocas unidades, cada barra es un conteo "
           "chico: una unidad de diferencia mueve la precisión varios puntos.")
    yield ""
    yield "## 1. Métricas sobre el mismo conjunto de prueba"
    yield ""
    yield f"![Métricas de B0, B1, M1 y M1-sin-B1]({ruta_metricas})"
    yield ""
    yield (f"B1 tiene la mejor precisión ({b1['precision']:.2f}) sin perder recall de verificación; se abstiene en "
           f"{b1['abstencion']} unidades. M1 nunca se abstiene: gana VN donde B1 dudaba, pero pierde recall "
           f"({m1['recall']:.2f}). Sin B1 como rasgo, la precisión de M1 cae a {valores['M1-sin-B1']['precision']:.2f}.")
    yield ""
    yield "## 2. Matriz de errores"
    yield ""
    yield f"![Matriz de errores por método]({ruta_matriz})"
    yield ""
    yield (f"Las {conteos['B1']['DESCARTADO', REVISAR]} abstenciones de B1 caen sobre avisos DESCARTADO: no le "
           f"cuestan ningún aviso real. Los {conteos['M1']['SUSTENTADO', REFUTAR]} FN de M1 son avisos reales que "
           "B1 confirmaba.")
    yield ""
    yield "## 3. Confianza de M1 por unidad"
    yield ""
    yield f"![P(SUSTENTADO) por unidad]({ruta_prob})"
    yield ""
    yield (f"Cada punto es una unidad de prueba, con la probabilidad que le dio M1 sin haberla visto al entrenar; los "
           f"rombos son las unidades reservadas de r03 con el modelo congelado. M1 se equivoca en {len(errores_m1)} "
           f"unidades (puntos del lado incorrecto del umbral): "
           + ", ".join(f"{u} ({p:.2f})" for u, p, _ in sorted(errores_m1)) + ". "
           f"{len(cerca)} unidades quedan a menos de 0,1 del umbral, donde una zona de abstención las mandaría a "
           "revisión. "
           + "".join(f"La unidad INDETERMINADO {u} recibe P = {p:.2f}, una decisión aparentemente segura sobre un "
                     "caso cuya verdad no se conoce. " for u, p, e, r in puntos if e == "INDETERMINADO")
           + "**La probabilidad es una estimación, no una confirmación.**")
    yield ""
    yield "## 4. B0 y B1 por familia"
    yield ""
    yield f"![Precisión y abstención por familia]({ruta_familias})"
    yield ""
    b0p = {n: por_familia[n, "B0"]["precision"] or 0 for n, _ in por_familia}
    b1p = {n: por_familia[n, "B1"]["precision"] or 0 for n, _ in por_familia}
    mejora = all(b1p[n] > b0p[n] for n in b1p)
    peor = min(b1p, key=b1p.get)
    abst = max(b1p, key=lambda n: por_familia[n, "B1"]["frac_abstencion"] or 0)
    yield ((f"B1 mejora la precisión de B0 en todas las familias. " if mejora else "") +
           f"Su precisión más baja es en {peor} ({b0p[peor]:.2f} → {b1p[peor]:.2f})"
           + (": un ETag coherente con el tamaño y la fecha no prueba que el primer campo sea un inodo"
              if peor.startswith("ETag") else "")
           + f". Donde más se abstiene es en {abst} "
           f"({por_familia[abst, 'B1']['frac_abstencion']:.2f}).")
    yield ""
    yield "## 5. Detección del escáner"
    yield ""
    yield f"![Detección frente a condiciones sembradas]({ruta_deteccion})"
    yield ""
    yield (f"En el inventario evaluable hay {deteccion['si', False]} omisiones y {deteccion['no', True]} "
           "condiciones ausentes que se reportaron. Los falsos negativos de verificación de la sección 2 "
           "se miden sobre unidades de hallazgos ya reportados. Ver [`omisiones.md`](omisiones.md#lectura).")
    yield ""


def main():
    texto = "\n".join(generar()) + "\n"
    INDICE.write_text(texto, encoding="utf-8")
    print(f"{INDICE.relative_to(RAIZ)} y {DIRECTORIO.relative_to(RAIZ)}/*.svg")


if __name__ == "__main__":
    main()
