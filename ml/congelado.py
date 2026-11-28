"""M1 congelado: la variante M1 entrenada con las 30 unidades de S28–S46, guardada en JSON.

Uso: `uv run python -B -m ml.congelado` escribe ml/modelo-m1.json.
El commit de ese archivo se hace antes de adquirir los escenarios reservados (r03): su fecha
prueba que el modelo no los vio. Después solo se lee con `cargar()` y `probabilidad()`, que
no dependen de scikit-learn. Se usa JSON y no `pickle` para que el modelo sea legible.
"""

import json
import math
import sys

from parser.normalizar import RAIZ
from verification.baselines import CONFIRMAR, REFUTAR

RUTA = RAIZ / "ml" / "modelo-m1.json"
VARIANTE = "M1"


def congelar(filas):
    """Dict serializable con todo lo necesario para reproducir P(SUSTENTADO) sin scikit-learn."""
    import sklearn  # solo para congelar: cargar() y probabilidad() no lo necesitan

    from ml.m1 import UMBRAL, VARIANTES, matriz, modelo, objetivo

    columnas = VARIANTES[VARIANTE]
    clasificador = modelo().fit(matriz(filas, columnas), objetivo(filas))
    return {
        "variante": VARIANTE,
        "modelo": "sklearn.linear_model.LogisticRegression",
        "hiperparametros": {k: v for k, v in clasificador.get_params().items()
                            if k in ("C", "l1_ratio", "class_weight", "fit_intercept", "max_iter", "tol",
                                     "random_state", "solver")},
        "scikit_learn": sklearn.__version__,
        "umbral": UMBRAL,
        "decision": f"{CONFIRMAR} si P(SUSTENTADO) >= umbral; {REFUTAR} en otro caso; nunca se abstiene",
        "entrenamiento": {
            "unidades": len(filas),
            "sustentado": sum(f["etiqueta"] == "SUSTENTADO" for f in filas),
            "descartado": sum(f["etiqueta"] == "DESCARTADO" for f in filas),
            "lista": sorted(f["unidad"] for f in filas),
        },
        "intercepto": float(clasificador.intercept_[0]),
        # Mismo orden que ml.rasgos.COLUMNAS; un coeficiente positivo empuja hacia SUSTENTADO.
        "coeficientes": dict(zip(columnas, map(float, clasificador.coef_[0]))),
    }


def cargar(ruta=RUTA):
    with open(ruta, encoding="utf-8") as archivo:
        return json.load(archivo)


def probabilidad(congelado, vector):
    """P(SUSTENTADO) para un dict de rasgos: sigmoide de intercepto + Σ coeficiente·rasgo."""
    z = congelado["intercepto"] + sum(c * float(vector[r]) for r, c in congelado["coeficientes"].items())
    return 1 / (1 + math.exp(-z))


def decidir(congelado, vector):
    return CONFIRMAR if probabilidad(congelado, vector) >= congelado["umbral"] else REFUTAR


def escribir(congelado, ruta=RUTA):
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(congelado, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


def main():
    from ml.dataset import construir

    congelado = congelar(construir())
    escribir(congelado)
    print(f"{congelado['entrenamiento']['unidades']} unidades, {len(congelado['coeficientes'])} rasgos → "
          f"{RUTA.relative_to(RAIZ)}", file=sys.stderr)


if __name__ == "__main__":
    main()
