# Handoff — TP Final SOR2 A6-B (al 2026-11-28)

Punto de entrada para una sesión nueva. Se trabaja **en español** y paso a paso: el usuario está aprendiendo pentesting y ML y prefiere entender cada decisión antes de implementarla.

## Qué es el TP

Hay que verificar los avisos de Nmap y Nikto con evidencia independiente, etiquetarlos como `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO`, y comparar tres métodos sobre los mismos casos: **B0** (aceptar todo), **B1** (reglas técnicas explícitas) y **M1** (un clasificador supervisado sencillo). No se trata de predecir la severidad CVSS. Leé primero la [consigna](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf), sobre todo las Actividades 4 a 8 (páginas 3–5), y [`AGENTS.md`](../AGENTS.md), que fija las reglas de evidencia para cada adquisición.

## Estado

- **Repositorio:** se trabaja en `main`. El remoto es `SantiagoZarate/sor-2-tp-final` (privado), con push por el alias SSH `github.com-personal`. Para `gh`, usar el token de esa cuenta: `GH_TOKEN=$(gh auth token --user SantiagoZarate)`, porque la cuenta activa es otra. El PR #1 (S14–S48, M1 y Actividad 8) ya está mergeado.
- **Escenarios:** el laboratorio tiene S01–S48. S47 y S48 son los escenarios **reservados** de la Actividad 8 (ver abajo). Hasta S27 todos los avisos adjudicados (23) son `SUSTENTADO`. Las tandas S28–S46 se diseñaron para que la **heurística del escáner** falle en un escenario y acierte en su par, y son las que dan los primeros `DESCARTADO`.

  | Familia | Escenarios | Mecanismo del error |
  | --- | --- | --- |
  | [Métodos HTTP](escenarios-metodos-http.md) | S28–S31; S47–S48 reservados | Nikto y Nmap solo leen `Allow`. |
  | [ETag con inodo](escenarios-etag-inodos.md) | S32–S35, S45 | Cualquier ETag de 3 campos se toma como inodo. |
  | [Soft-404 dinámico](escenarios-soft404-dinamico.md) | S36–S39 | Un token por solicitud rompe la comparación de hash. |
  | [Identificación](escenarios-identificacion-servicios.md) | S40–S44, S46 | Nombre deducido de la tabla de puertos; banner `Server` falso. |

- **Corridas:** cada familia tiene dos. `r01` (`2026-11-26-*-r01`) se hizo en Docker sobre macOS y `r02` (`2026-11-27-*-r02`) en la VM Debian. `r02` reproduce `r01` y agrega S45 y S46, los negativos difíciles. Una réplica no suma grupos independientes. Métodos HTTP tiene además `2026-11-27-metodos-http-r03` (S47, S48), la corrida reservada.
- **Regla de adjudicación:** está en [`verification/reglas-adjudicacion.md`](../verification/reglas-adjudicacion.md). Se adjudica la afirmación sobre la instancia, nunca el impacto. T1 (atributo de la respuesta) se separa de T2 (inferencia sobre el servicio). La unidad es mecanismo × escenario, y las afirmaciones ligadas no suman unidades.
- **Docente:** se le envió la [consulta](consulta-profesor-m1.md) para validar esa regla, en especial el caso de Nikto `600050` con banner falso. **Todavía no respondió.** Si cambia la regla, solo hay que regenerar las referencias.
- **Resultado actual (desarrollo, sin r03):** [`results/comparacion-familias.md`](../results/comparacion-familias.md), con 30 unidades T2.

  | | Precisión | Recall | F1 | FP | Abstención |
  | --- | --- | --- | --- | --- | --- |
  | B0 | 0,67 | 1,00 | 0,80 | 10 | 0 % |
  | B1 | 0,87 | 1,00 | 0,93 | 3 | 10 % |

  - **Errores de B1:** `S41·banner` y `S46·banner` (banner Apache falso) y `S45` (ETag con tamaño y mtime reales). En los tres, la evidencia externa coincide con el escáner.
  - **Abstenciones:** `S36` y `S38` (reserva con token) y `S43` (servicio mudo en 3306).
  - **Por qué importan:** esos seis casos son donde M1 tiene que mostrar si aporta algo. M1 no corrige ninguno de los tres errores (ver [M1: estado](#m1-estado)).
- **M1:** hecho y congelado; ver [M1: estado](#m1-estado).
- **Actividad 7:** completa; ver [Actividad 7](#actividad-7-completa).
- **Actividad 8:** hecha; ver [Actividad 8](#actividad-8-hecha). `informe/` sigue vacío. La comparación vieja de S01–S27 ([`comparacion-b0-b1.md`](../results/comparacion-b0-b1.md), generada por `verification/comparar.py`) todavía no está integrada con `comparar_familias.py`.

## Reproducir

Desde la raíz, con Python 3.10+ y sin dependencias:

```sh
python3 -B -m unittest discover -s parser
python3 -B -m unittest discover -s verification
python3 -B -m parser.normalizar | wc -l                      # 3870 observaciones (8 de r03)
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.comparar > results/comparacion-b0-b1.md
python3 -B -m verification.omisiones > results/omisiones.md
```

M1 y los gráficos necesitan scikit-learn y matplotlib, instalados con uv (`pyproject.toml`, `uv.lock`, Python 3.12 fijado en `.python-version`):

```sh
uv run python -B -m unittest discover -s ml
uv run python -B -m ml.dataset                               # escribe data/m1-dataset.csv
uv run python -B -m ml.m1 > results/comparacion-m1.md
uv run python -B -m ml.congelado                             # reescribe ml/modelo-m1.json (no cambia si el dataset no cambia)
uv run python -B -m unittest discover -s reports
uv run python -B -m reports.generar 2026-11-27-metodos-http-r03 S47   # y S48: reports/<corrida>-<escenario>.md
uv run python -B -m ml.graficos                              # results/graficos.md y results/graficos/*.svg
```

Lo único que cambia entre corridas son las columnas de tiempo de `comparacion-familias.md` y `comparacion-m1.md`.

## Arquitectura

- **Parser:** [`parser/normalizar.py`](../parser/normalizar.py) convierte en JSON Lines los reportes nativos listados en [`parser/reportes.csv`](../parser/reportes.csv). Clasifica los avisos por ID de Nikto (`AVISOS_NIKTO`). En los XML de Nmap, la columna `campos_nmap` decide si también `service/@name` se toma como afirmación.
- **Familias:** cada [`verification/familias/<familia>.py`](../verification/familias/INTERFAZ.md) implementa la misma interfaz:
  - `afirmaciones()` define qué se adjudica, con su tipo, grupo, unidad y ligadura;
  - `adjudicar()` arma la referencia con controles internos (`stat`, `/proc`, configuración, árbol, registros) y escribe `data/<corrida>-referencias.csv`;
  - `b1()` decide **solo** con evidencia externa archivada; los tests auditan qué archivos lee.
- **Comparador:** [`verification/comparar_familias.py`](../verification/comparar_familias.py) decide B0 y B1 antes de leer la referencia. Informa métricas por unidad (lectura principal), por familia, por corrida y por afirmación (solo descriptivo). `metricas()` acepta cualquier método cuya decisión esté en `fila[<método en minúsculas>]`.
- **Corridas reservadas:** una familia puede declarar `RESERVADAS` (hoy solo `metodos_http`, con r03). `comparar_familias` las saca de las métricas de desarrollo y las muestra aparte; `ml/dataset.construir()` las excluye y `construir(reservadas=True)` las devuelve para evaluar.
- **M1:** [`ml/rasgos.py`](../ml/rasgos.py) calcula 30 rasgos externos reutilizando los lectores de B1; [`ml/dataset.py`](../ml/dataset.py) arma una fila por unidad con pliegue familia × grupo; [`ml/m1.py`](../ml/m1.py) entrena, valida y genera el reporte, con la sección de reservados. [`ml/congelado.py`](../ml/congelado.py) guarda y aplica [`ml/modelo-m1.json`](../ml/modelo-m1.json) sin scikit-learn. [`ml/test_m1.py`](../ml/test_m1.py) audita columnas prohibidas, archivos leídos y la exclusión de r03.
- **Reportes:** [`reports/generar.py`](../reports/generar.py) arma el reporte técnico de una corrida y un escenario (Actividad 8).
- **Omisiones:** [`verification/omisiones.py`](../verification/omisiones.py) cruza el inventario [`data/condiciones-sembradas.csv`](../data/condiciones-sembradas.csv), donde se anota a mano si la condición está presente, con los reportes normalizados, de donde sale si se reportó. En las familias, además, comprueba el inventario contra la referencia.
- **Gráficos:** [`ml/graficos.py`](../ml/graficos.py) dibuja los datos de las comparaciones. Los SVG son deterministas y un test exige que los del repo coincidan con una regeneración: si cambian los datos, hay que regenerarlos.

## M1: estado

Primera versión en [`results/comparacion-m1.md`](../results/comparacion-m1.md). Decisiones tomadas con el usuario:

- **Datos:** sin S01–S27, porque son de otras familias y todas SUSTENTADO. Una fila por unidad (30: 20 S y 10 D).
- **Validación:** se deja afuera un grupo por vez, con la clave **familia × grupo** (`grupo` se repite entre familias). Hay 6 pliegues de prueba con 25 unidades; ETag Apache, soft-404 Nginx y MariaDB solo entrenan.
- **Modelo:** `LogisticRegression(class_weight="balanced", C=1.0)` con umbral 0,5 y sin abstención, más la ablación `M1-sin-B1`.
- **No se agregaron rasgos para el banner falso:** S41 y S46 están en el mismo pliegue, así que al probarlo el entrenamiento no tiene ningún banner falso. Agregar rasgos después de ver los fallos sería ajustar sobre la prueba. Queda como trabajo futuro, y requiere otro grupo independiente de banner falso.
- **`INDETERMINADO` no entra al entrenamiento:** M1 es binario y un caso `INDETERMINADO` no tiene verdad conocida. Cargarlo como DESCARTADO viola la Actividad 5, y un modelo de tres clases con tan pocos casos aprendería a reconocer escenarios raros. `ml/dataset.py` y `comparar_familias.metricas()` ya lo excluyen.
  - **No es obligatorio tener casos:** la consigna pide asignar una de las tres etiquetas a cada caso, no que haya de las tres. La "fracción indeterminada" de la Actividad 7 es la abstención de los métodos (`REVISAR` de B1), que ya se mide.
  - **Estado actual:** S28–S46 no produjo ninguno. En la comparación, el único es S47 (corrida reservada, Actividad 8). Fuera de ella está la atribución del frontal en S13 (`data/2026-11-21-s13-atribucion-revision.csv`), que no entra a la comparación. Si no se agregan casos, documentarlo en las limitaciones del informe.
  - **Para qué servirían:** solo para la evaluación. B0 los confirmaría, B1 debería abstenerse y M1 decidiría igual porque no tiene abstención. Si se agrega una zona de abstención a M1 (por ejemplo, P entre 0,4 y 0,6), mostrarían si la usa bien.

Resultado sobre las 25 unidades de prueba:

| | Precisión | Recall | F1 | FP | FN | Abst. |
| --- | --- | --- | --- | --- | --- | --- |
| B0 | 0,64 | 1,00 | 0,78 | 9 | 0 | 0 % |
| B1 | 0,84 | 1,00 | 0,91 | 3 | 0 | 8 % |
| M1 | 0,81 | 0,81 | 0,81 | 3 | 3 | 0 % |
| M1-sin-B1 | 0,68 | 0,81 | 0,74 | 6 | 3 | 0 % |

**Lectura:**

- **No supera a B1.** Repite sus tres errores: S41 y S46 tienen el mismo vector que S40, y S45 el mismo que S35.
- **Decide las abstenciones de S38 y S43:** las acierta, pero en S43 es por una correlación con las reservas de soft-404, no por el caso.
- **Agrega FN:** S38 y S39 `archivo-real` y S42·banner, por el sesgo de los pocos ejemplos de cada familia en entrenamiento.
- **Sin B1 empeora:** el aporte de M1 viene sobre todo de copiar la regla.

## Actividad 7 (completa)

Detalle, punto por punto de la consigna, en [`actividad-7-comparacion.md`](actividad-7-comparacion.md). Se cerraron tres huecos:

- **Matriz de errores** en las dos comparaciones. Muestra que las abstenciones de B1 caen solo sobre avisos DESCARTADO.
- **Omisiones del escáner** en [`results/omisiones.md`](../results/omisiones.md): 14 VP, **0 omisiones**, 6 avisos falsos y 12 VN. Es un resultado del diseño, no un mérito del escáner, porque cada problema se sembró donde Nikto mira.
- **Cinco gráficos** en [`results/graficos.md`](../results/graficos.md).

## Actividad 8 (hecha)

Detalle completo, con decisiones, resultado y limitaciones, en [`actividad-8-escenarios-reservados.md`](actividad-8-escenarios-reservados.md). En resumen:

1. **M1 congelado** en `ml/modelo-m1.json` (commit `5b940fa`), antes de crear S47 y S48.
2. **Laboratorio:** S47 (Apache con Basic, `401`) y S48 (Nginx con `limit_except … deny all`, `403`). Cada uno anuncia lo mismo que S30 y S28, respectivamente.
3. **Adquisición r03** en la VM: `scans/adquirir-metodos-http.sh <raíz> <dir> S47 S48`.
4. **Integración:** S47 es `INDETERMINADO` (R7) y S48 `DESCARTADO`. Las métricas de desarrollo no cambiaron.
5. **Reportes:** [`S47`](../reports/2026-11-27-metodos-http-r03-S47.md) y [`S48`](../reports/2026-11-27-metodos-http-r03-S48.md).

| Unidad | Referencia | B0 | B1 | M1 congelado |
| --- | --- | --- | --- | --- |
| S47·anuncio-allow | INDETERMINADO | CONFIRMAR | REVISAR | REFUTAR (P=0,19) |
| S48·anuncio-allow | DESCARTADO | CONFIRMAR ✗ | REFUTAR ✓ | REFUTAR ✓ (P=0,12) |

En S47, M1 da una probabilidad que parece segura sobre un caso sin verdad conocida, porque el rasgo que lo distingue (`metodos_control_falta`) nunca se vio en entrenamiento. Es el ejemplo de que confianza ≠ confirmación.

**Para la oral:** [`conceptos-basicos-ml.md`](conceptos-basicos-ml.md) explica el formato JSON, la sigmoide, los hiperparámetros, el umbral, los coeficientes y la regularización con los números de M1. Se va ampliando con las preguntas del usuario.

## Siguiente paso

- **Informe (`informe/`):** ver [`handoff-informe.md`](handoff-informe.md), que tiene los requisitos de la plantilla, las decisiones pendientes y de dónde sale cada sección. El usuario agregó la plantilla [`TPFinal_SOR2_S2_Plantilla.docx.pdf`](TPFinal_SOR2_S2_Plantilla.docx.pdf), que todavía no está en git. Las bases son [`actividad-7-comparacion.md`](actividad-7-comparacion.md), [`actividad-8-escenarios-reservados.md`](actividad-8-escenarios-reservados.md), los documentos de escenarios y [`results/graficos.md`](../results/graficos.md).
- **README.md:** está desactualizado (todavía dice que faltan avisos refutados). Tiene que cubrir instalación, ejecución y reproducción, y puede partir de la sección [Reproducir](#reproducir).
- **Revisión pendiente del usuario:** las acciones recomendadas de `reports/generar.py` (`ACCIONES`, `ACCIONES_T1`) las escribió el asistente y el usuario todavía no las revisó.
- **Opcionales:**
  - integrar S01–S27 (`comparar.py`) con `comparar_familias.py`;
  - M1 con S01–S27 como positivos, solo en entrenamiento;
  - una zona de abstención para M1, que habría que decidir **sin** mirar r03;
  - extender la «confirmación empírica» del generador a las otras familias;
  - escenarios con un problema fuera de la cobertura del escáner, para medir omisiones reales (el usuario eligió no hacerlo por ahora).

## Laboratorio y VM

- **Acceso a la VM:** `ssh santiago@192.168.64.6` por clave (`~/.ssh/id_ed25519`). Es Debian 13 arm64, con Docker 29, Compose v5, Nmap 7.95 y Nikto 2.6.1 en `~/.local/share/nikto-2.6.1/program/nikto.pl`, sin wrapper en el PATH. No hay `rsync`.
- **Directorios de trabajo:** r02 en `~/sor2-r02.hNo3hTQh` y r03 en `~/sor2-r03.uqdjmt09`, cada uno con `lab/`, `scans/` y `bin/nikto`. Para una corrida nueva, crear otro con `mktemp -d ~/sor2-rNN.XXXXXXXX` y comparar los hashes de `compose.yaml` y del script con los del Mac.
- **Copias a la VM:** usar `COPYFILE_DISABLE=1 tar --no-xattrs -czf - … | ssh … tar -xzf -`. Sin eso viajan archivos `._*` de macOS; en r02 pasó, sin efecto, y está documentado.
- **Scripts:** `scans/adquirir-*.sh` corren en macOS y en Debian. Las rutas de Nikto y Nmap se pasan con variables `NIKTO_*` y `NMAP_*`. Cada corrida va a un directorio nuevo; la evidencia se trae a `scans/evidencia/<corrida>/` y se agrega al manifiesto.
- **Docker en el Mac:** es OrbStack, que hay que levantar con `orb start`. Tiene contenedores de otros proyectos (`supabase_*`): no tocarlos.

## Cuidados

- **Credenciales:** no guardarlas en el repo ni en la evidencia. Por eso el registro de MariaDB (S44) no se capturó.
- **Contraseña de la VM:** quedó escrita en el chat de dos sesiones; conviene cambiarla. El acceso por clave no la necesita: no usarla ni guardarla.
- **Tamaño de los CSV de soft-404:** pesan ~1,8–1,9 MB cada uno. Si molestan, se pueden resumir por unidad.
- **Historial:** el [handoff histórico](handoff.md) y el [plan de ampliación](plan-ampliacion-dataset.md) explican decisiones anteriores (S01–S27, ejercicio del proxy S12/S13).
