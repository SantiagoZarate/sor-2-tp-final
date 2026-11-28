# Actividad 7: comparación experimental

Qué pide la Actividad 7 de la [consigna](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf) (página 4), dónde se cumple cada punto y qué conviene decir de cada resultado. Sirve como base para la sección de resultados del informe y para la oral.

## Qué pide la consigna y dónde está

| Punto de la consigna | Dónde se cumple |
| --- | --- |
| Aplicar B0, B1 y M1 sobre el mismo conjunto de prueba | [`comparacion-m1.md`](../results/comparacion-m1.md): las 25 unidades de prueba (6 pliegues, un grupo afuera por vez). B0 y B1 se calculan sobre esas mismas unidades. |
| Precisión, recall, FP, FN, F1, fracción indeterminada | Las tablas de métricas de [`comparacion-m1.md`](../results/comparacion-m1.md) y [`comparacion-familias.md`](../results/comparacion-familias.md). La «fracción indeterminada» es la abstención de cada método (`REVISAR` de B1). |
| Tiempo de procesamiento | B1 por familia, en [`comparacion-familias.md`](../results/comparacion-familias.md); rasgos, entrenamiento y predicción de M1 por pliegue, en [`comparacion-m1.md`](../results/comparacion-m1.md#tiempo). Todo está en el orden de los milisegundos. |
| Separar la detección del escáner de la verificación posterior | La detección se mide en [`omisiones.md`](../results/omisiones.md): ¿el escáner avisó de la condición sembrada? La verificación se mide en las comparaciones: sobre lo avisado, ¿se confirma o se refuta? |
| Considerar problemas presentes no reportados (omisiones) | [`omisiones.md`](../results/omisiones.md), a partir del inventario [`data/condiciones-sembradas.csv`](../data/condiciones-sembradas.csv). |
| Reportar por escenario, sin contar como independientes los reportes repetidos | La unidad es mecanismo × escenario (regla R5) y las afirmaciones ligadas no suman (R4). Las réplicas r01 y r02 no suman casos. Las métricas por afirmación se muestran solo como descripción. |
| Entregable: tablas, gráficos, matriz de errores, interpretaciones y limitaciones | Tablas y matrices en las comparaciones; [gráficos](../results/graficos.md); interpretaciones y limitaciones, abajo y en cada resultado. |

## Qué se agregó para cerrar los huecos

Antes de estos tres commits, la comparación ya tenía métricas, tiempos y resultados por unidad. Faltaban tres cosas:

| Commit | Hueco | Qué se hizo |
| --- | --- | --- |
| `29fe0e2` | Matriz de errores | `tabla_matriz()` en [`comparar_familias.py`](../verification/comparar_familias.py): referencia × decisión (CONFIRMAR, REFUTAR, REVISAR), en las dos comparaciones. Un test comprueba que coincide con `metricas()`. |
| `72c2eda` | Omisiones | Inventario de 37 condiciones sembradas y [`verification/omisiones.py`](../verification/omisiones.py), que calcula si el escáner las reportó. |
| `6974cf2` | Gráficos | [`ml/graficos.py`](../ml/graficos.py): cinco SVG deterministas y [`results/graficos.md`](../results/graficos.md). |

### Por qué la matriz y no solo la tabla de métricas

La tabla plana ya tenía VP, FP, FN, VN y abstenciones, pero mezclaba dos tipos de abstención que no cuestan lo mismo:

- **REVISAR ante un aviso SUSTENTADO:** el problema real queda sin confirmar. Cuenta como FN.
- **REVISAR ante un aviso DESCARTADO:** no es un error. Solo cuesta una revisión manual.

La matriz separa los dos casos.

### Cómo se miden las omisiones

- **Unidad:** escenario × condición sembrada.
- **«Presente»:** sale del diseño del escenario y de su evidencia. Se anota en el inventario con un enlace.
- **«Reportado»:** **no se anota a mano**. El script lo calcula desde los reportes normalizados: busca el ID de Nikto de la condición o, en S28–S48, alguna afirmación T2 de la familia.
- **Controles cruzados:**
  - en las familias, el script comprueba que la referencia coincida con el inventario, y si no coincide falla;
  - exige que las réplicas r01 y r02 coincidan en la detección.
- **Universo:** solo condiciones que el escáner evaluó y cuya presencia se conoce. Quedan fuera:
  - TLS (S09, S10): el escáner no lo evaluó;
  - S26 y S27: `http-auth` no evalúa si el documento está expuesto;
  - S47: no se sabe qué pasa con credenciales;
  - identificación y atribución al frontal: son afirmaciones sobre la identidad del servicio, no problemas presentes o ausentes.

## Resultados

### Sobre las 25 unidades de prueba

| | Precisión | Recall | F1 | FP | FN | Abst. |
| --- | --- | --- | --- | --- | --- | --- |
| B0 | 0,64 | 1,00 | 0,78 | 9 | 0 | 0 % |
| B1 | 0,84 | 1,00 | 0,91 | 3 | 0 | 8 % |
| M1 | 0,81 | 0,81 | 0,81 | 3 | 3 | 0 % |
| M1-sin-B1 | 0,68 | 0,81 | 0,74 | 6 | 3 | 0 % |

Matriz de errores (SUSTENTADO → CONFIRMAR / REFUTAR / REVISAR; DESCARTADO → CONFIRMAR / REFUTAR / REVISAR):

| | SUSTENTADO (16) | DESCARTADO (9) |
| --- | --- | --- |
| B0 | 16 / 0 / 0 | 9 / 0 / 0 |
| B1 | 16 / 0 / 0 | 3 / 4 / 2 |
| M1 | 13 / 3 / 0 | 3 / 6 / 0 |
| M1-sin-B1 | 13 / 3 / 0 | 6 / 3 / 0 |

### Detección del escáner (32 escenarios × condición)

| | Reportado | Sin aviso |
| --- | ---: | ---: |
| Problema presente | 14 | 0 |
| Problema ausente | 6 | 12 |

Recall de detección 1,00; precisión de detección 0,70.

## Lecturas para la oral

1. **B1 es el mejor método en este laboratorio.** Tiene la precisión más alta sin perder ningún aviso real. Sus 2 abstenciones caen sobre avisos DESCARTADO, así que su costo es solo revisión manual.
2. **M1 cambia errores por errores.**
   - Nunca se abstiene: decide los casos donde B1 dudaba y gana 2 VN.
   - A cambio, rechaza 3 avisos reales que B1 confirmaba: S38 y S39 `archivo-real` y S42·banner.
   - El F1 de M1 (0,81) queda por debajo del de B1 (0,91).
3. **Sin B1 como rasgo, M1 duplica los FP.** Lo que aporta viene sobre todo de copiar la regla (ablación `M1-sin-B1`).
4. **La confianza de M1 no indica si acierta** ([gráfico 3](../results/graficos.md#3-confianza-de-m1-por-unidad)):
   - los banners falsos de S41 y S46 reciben P=0,91, más que muchos aciertos;
   - 5 unidades quedan a menos de 0,1 del umbral;
   - S47, sin verdad conocida, recibe P=0,19.
5. **El escáner no omitió nada, pero es por diseño.** Todos sus errores son avisos falsos (S29, S31, S48, S34, S45, S36). Cada problema se sembró donde Nikto mira, así que el recall de detección de 1,00 vale solo dentro de ese universo. Como no hubo omisiones, los FN del pipeline completo son exactamente los FN de la verificación.
6. **B1 no es independiente de la referencia.** En métodos HTTP, soft-404 e identificación comparte controles externos con ella, así que el acuerdo en esos casos reproduce el control compartido y no es una validación independiente. La referencia agrega los controles internos, que B1 no lee.

## Limitaciones

- **Pocos casos:** 25 unidades de prueba y 30 de desarrollo. Una unidad mueve la precisión varios puntos. Los grupos con una sola clase (ETag Apache, soft-404 Nginx, MariaDB) solo entrenan y no tienen métrica de prueba.
- **Réplicas, no grupos nuevos:** r02 repite r01 en otro entorno. Prueba reproducibilidad, pero no agrega casos independientes.
- **Universo de detección acotado:** no se sembraron problemas fuera de la cobertura del escáner. Ejemplos: escritura habilitada solo en un subdirectorio, o un listado en una ruta que Nikto no prueba. Esas omisiones no se miden.
- **Fracción indeterminada:** `INDETERMINADO` no entra en ninguna métrica, porque no tiene verdad conocida. El único caso de la comparación es S47, en la corrida reservada. Lo que se mide como «fracción indeterminada» es la abstención de los métodos.
- **Tiempos:** son de milisegundos y varían entre ejecuciones. Sirven para comparar órdenes de magnitud, no como benchmark.
- **S01–S27:** su comparación B0/B1 está aparte ([`comparacion-b0-b1.md`](../results/comparacion-b0-b1.md)) y no entra en las métricas de M1. Para la detección sí cuentan: están en el inventario de omisiones.

## Reproducir

```sh
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.omisiones > results/omisiones.md
uv run python -B -m ml.m1 > results/comparacion-m1.md
uv run python -B -m ml.graficos            # results/graficos.md y results/graficos/*.svg
```

Los SVG se pueden insertar tal cual en PowerPoint y Word (Microsoft 365). Google Slides no acepta SVG.
