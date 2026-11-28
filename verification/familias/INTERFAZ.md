# Interfaz de un módulo de familia

Cada `verification/familias/<nombre>.py` expone:

| Nombre | Contenido |
| --- | --- |
| `FAMILIA` | Nombre legible, p. ej. `"Métodos HTTP"`. |
| `CORRIDAS` | Corridas de `scans/evidencia/` que cubre, por ejemplo r01 (macOS) y r02 (Debian). Una réplica no cambia la unidad ni agrega grupos. |
| `RESERVADAS` (opcional) | Corridas de `CORRIDAS` adquiridas después de congelar M1 (Actividad 8). Tienen referencia y B1 como las demás, pero `comparar_familias` las muestra aparte y `ml/dataset.py` nunca las usa para entrenar ni validar. |
| `REFERENCIAS` | Tupla con un CSV de referencia por corrida (`data/<corrida>-referencias.csv`). |
| `afirmaciones(observaciones)` | Recibe la lista de `parser.normalizar.normalizar()` y devuelve, para cada observación de la familia que **se adjudica**, un dict con `clave` (cadena estable y única), `fila` (la observación), `texto` (afirmación adjudicable en castellano, regla R2/R3), `tipo` (`"T1"` o `"T2"`, regla R1), `grupo`, `unidad` (mecanismo × escenario, R5) y `ligada_a` (clave de la afirmación principal o `""`, R4). Las observaciones no adjudicadas (fuera de la familia o sin control) no se devuelven; se listan en `excluidas(observaciones)` con su motivo. |
| `excluidas(observaciones)` | Pares `(observación, motivo)` de la corrida que no se adjudican. |
| `b1(fila)` | `verification.baselines.Decision` usando **solo evidencia visible desde afuera** archivada en la corrida. Nunca inventario, configuración, `stat`, árbol, `/proc` ni registros del servidor. Si comparte un control con la referencia, decirlo en `B1_RELACION`. |
| `B1_REGLA`, `B1_RELACION` | Texto para la tabla de la comparación: qué evidencia usa B1 y qué comparte con la referencia. |
| `adjudicar(afirmacion)` | `(etiqueta, motivo, evidencia)` con los controles independientes, incluidos los internos. Solo lo usa `python3 -B -m verification.familias.<nombre> --referencias`, que reescribe los CSV de `REFERENCIAS`. |
| `referencias()` | Lee el CSV y devuelve `{clave: fila}`. |

Columnas del CSV: `clave, corrida, escenario, grupo, unidad, tipo, ligada_a, herramienta, id, metodo, ruta, valor_reportado, reporte, ubicacion, etiqueta, motivo, evidencia` (rutas relativas separadas por ` ; `).
