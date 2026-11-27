"""Dataset de M1: una fila por unidad T2 adjudicada (R4/R5), con rasgos externos y etiqueta.

Uso: `uv run python -B -m ml.dataset` escribe data/m1-dataset.csv y muestra la tabla.
`clave`, `unidad` y `pliegue` solo identifican la fila; nunca entran al modelo (R8).
Las corridas reservadas (adquiridas después de congelar M1) nunca entran al dataset de
desarrollo; `construir(reservadas=True)` devuelve solo esas, para evaluar el modelo congelado.
"""

import csv
import sys

from parser.normalizar import RAIZ, normalizar
from verification.comparar_familias import cargar_familias, evaluar, representativas
from verification.comparar_familias import reservadas as corridas_reservadas
from ml.rasgos import COLUMNAS, FAMILIAS, rasgos

SALIDA = "data/m1-dataset.csv"
IDENTIFICACION = ("clave", "unidad", "pliegue", "etiqueta")


def construir(observaciones=None, reservadas=False):
    """Lista de dicts: identificación, rasgos, `familia` y la fila evaluada (`evaluada`, para B0/B1).

    Por defecto, el dataset de desarrollo: sin corridas reservadas y sin INDETERMINADO (R7).
    Con `reservadas=True`, solo las corridas reservadas, con INDETERMINADO incluido: no se entrena
    con ellas, solo se mira qué decide el modelo congelado.
    """
    observaciones = normalizar() if observaciones is None else observaciones
    filas = []
    for familia in cargar_familias():
        evaluadas, _ = evaluar(familia, observaciones)
        apartadas = corridas_reservadas(familia)
        t2 = [f for f in evaluadas if f["tipo"] == "T2"
              and (f["fila"]["corrida"] in apartadas) == reservadas
              and (reservadas or f["ref"]["etiqueta"] != "INDETERMINADO")]
        for unidad, f in representativas(t2).items():
            filas.append({
                "clave": f["clave"],
                "unidad": unidad,
                # El grupo se repite entre familias (p. ej. «apache»): el pliegue es familia × grupo.
                "pliegue": f"{FAMILIAS[familia.FAMILIA]}·{f['grupo']}",
                "etiqueta": f["ref"]["etiqueta"],
                **rasgos(familia.FAMILIA, f, f["b1"]),
                "familia": familia.FAMILIA,
                "evaluada": f,
            })
    return filas


def escribir(filas, destino=RAIZ / SALIDA):
    with open(destino, "w", newline="", encoding="utf-8") as salida:
        escritor = csv.DictWriter(salida, fieldnames=(*IDENTIFICACION, *COLUMNAS), extrasaction="ignore",
                                  lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    filas = construir()
    escribir(filas)
    activos = [c for c in COLUMNAS if any(f[c] for f in filas)]
    print(f"{len(filas)} unidades → {SALIDA}", file=sys.stderr)
    print("\t".join(("unidad", "pliegue", "etiqueta", "rasgos≠0")))
    for f in filas:
        print("\t".join((f["unidad"], f["pliegue"], f["etiqueta"],
                         " ".join(f"{c}={f[c]:g}" if f[c] != 1 else c for c in activos if f[c]))))


if __name__ == "__main__":
    main()
