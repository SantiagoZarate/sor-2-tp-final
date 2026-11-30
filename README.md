# TP Final SOR2 — A6-B

Verificación de hallazgos de Nmap y Nikto mediante correlación de evidencias técnicas y un clasificador supervisado.

## Objetivo

Construir un laboratorio controlado, recopilar y normalizar hallazgos de Nmap y Nikto, verificarlos con evidencia independiente y comparar tres formas de decidir:

- **B0:** aceptar el reporte del escáner tal cual;
- **B1:** verificarlo con reglas técnicas explícitas sobre evidencia externa;
- **M1:** un clasificador supervisado (regresión logística).

Las etiquetas de referencia son **SUSTENTADO**, **DESCARTADO** e **INDETERMINADO**. Se asignan con controles internos que el escáner no ve (configuración efectiva, `stat`, `/proc`, árbol de archivos, registros), según la [regla de adjudicación](verification/reglas-adjudicacion.md). El objetivo no es predecir la criticidad CVSS: los CVE que citan los hallazgos se vinculan con su CVSS solo para revisar si aplican ([`results/aplicabilidad-cve.md`](results/aplicabilidad-cve.md)).

## Estado

La Fase 1 está completa. El informe académico está en [`informe/`](informe/): el Word entregado (`TPFinal_SOR2_2026_2s_ZarateSantiago.docx`) y las secciones en Markdown de las que se genera.

- **Laboratorio:** 48 escenarios (S01–S48) en Docker Compose. Cuatro **familias refutables** (métodos HTTP, ETag con inodo, soft-404 dinámico e identificación de servicios) tienen pares de escenarios que el escáner ve igual pero cuyo estado real difiere.
- **Datos:** 3870 observaciones normalizadas, de las que salen 30 unidades de desarrollo (20 `SUSTENTADO` y 10 `DESCARTADO`).
- **Resultados en desarrollo** ([comparación por familias](results/comparacion-familias.md)): B1 reduce los falsos positivos de 10 (B0) a 3, sin perder ningún hallazgo real (recall 1,00) y con un 10 % de abstención. Los 3 que quedan no se pueden refutar desde la red: dos banners falsos y un ETag coherente.
- **Resultados de M1** ([evaluación de M1](results/comparacion-m1.md)), sobre las 25 unidades de prueba, con validación dejando un grupo afuera por vez:

  | Método | Precisión | Recall | F1 | FP | FN |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | B0 | 0,64 | 1,00 | 0,78 | 9 | 0 |
  | B1 | 0,84 | 1,00 | 0,91 | 3 | 0 |
  | M1 | 0,81 | 0,81 | 0,81 | 3 | 3 |

  M1 no supera a B1. Sin la decisión de B1 como rasgo, empeora a F1 0,74: aprende sobre todo a copiar la regla.
- **Escenarios reservados** (S47, S48): se adquirieron después de congelar M1 en [`ml/modelo-m1.json`](ml/modelo-m1.json). En S47, que requiere credenciales y no se puede resolver desde afuera, B1 se abstiene y M1 refuta con P = 0,19. Los [reportes técnicos](reports/) muestran el detalle.
- **Tests:** 101 (`parser` 10, `verification` 70, `ml` 14, `reports` 7).

**Congelamiento de M1.** El modelo se versionó en el commit `5b940fa`, que es ancestro de `295fc96`, el commit que agrega S47 y S48. Desde entonces, `ml/modelo-m1.json` no cambió. Para comprobarlo:

```sh
git merge-base --is-ancestor 5b940fa 295fc96 && echo "congelado antes"
git log --oneline 5b940fa..HEAD -- ml/modelo-m1.json   # sin salida: no cambió
```

## Dónde leer

| Documento | Qué tiene |
| --- | --- |
| [`informe/TPFinal_SOR2_2026_2s_ZarateSantiago.docx`](informe/TPFinal_SOR2_2026_2s_ZarateSantiago.docx) | El informe final, en Word. |
| [`verification/reglas-adjudicacion.md`](verification/reglas-adjudicacion.md) | Qué se evalúa de cada aviso (R1–R8) y los casos límite. |
| [`results/comparacion-familias.md`](results/comparacion-familias.md) | B0 frente a B1 por unidad, familia y corrida, más los escenarios reservados. |
| [`results/comparacion-m1.md`](results/comparacion-m1.md) | Diseño, métricas, coeficientes y errores de M1. |
| [`results/omisiones.md`](results/omisiones.md) | Detección frente a las condiciones sembradas en el laboratorio. |
| [`results/aplicabilidad-cve.md`](results/aplicabilidad-cve.md) | CVE asociados a los hallazgos, su CVSS (NVD) y si aplican. |
| [`results/graficos.md`](results/graficos.md) | Los cinco gráficos de la comparación. |
| [`reports/`](reports/) | Reportes técnicos de S47 y S48, tal como los recibiría un analista. |
| [`docs/`](docs/) | Diseño de cada familia de escenarios, actividades y [notas de laboratorio](docs/apuntes/00-index.md). |

## Estructura

| Directorio | Contenido |
| --- | --- |
| `lab/` | Un proyecto de Docker Compose por tanda de escenarios, con su configuración versionada. |
| `scans/` | Scripts de adquisición (`adquirir-*.sh`) y evidencia de cada corrida (`scans/evidencia/`). |
| `parser/` | Normalización de los reportes nativos de Nmap (XML) y Nikto (JSON); ver su [esquema](parser/README.md). |
| `verification/` | Regla de adjudicación, familias (referencia y B1), comparadores, omisiones, aplicabilidad de CVE y tests. |
| `ml/` | Rasgos, dataset, entrenamiento y validación de M1, modelo congelado y gráficos. |
| `data/` | Referencias por corrida, dataset de M1, inventario de condiciones sembradas, aplicabilidad de CVE y respuestas del NVD (`data/nvd/`). |
| `results/` | Comparaciones generadas y gráficos SVG. |
| `reports/` | Generador del reporte técnico por escenario y los reportes de S47 y S48. |
| `docs/` | Consignas, diseño de escenarios, decisiones y notas. |
| `informe/` | Secciones del informe en Markdown, imágenes, diagramas de draw.io y `armar_docx.py`, que arma el Word con la plantilla de la cátedra (`uv run python informe/armar_docx.py`; necesita pandoc). |

### Evidencia

Cada corrida tiene su directorio, `scans/evidencia/<fecha>-<tanda>[-rNN]/`, que nunca se sobrescribe:

- en la raíz va lo que abarca toda la corrida: versiones de las herramientas, sistema operativo, configuración de Nikto y *digests* de las imágenes;
- en `S<NN>/` van los reportes nativos (`nmap.xml`, `nikto.json`) y los controles del escenario.

Cada comando deja `<nombre>.comando.txt`, `.stdout.txt`, `.stderr.txt` y `.exit.txt`. No se guardan credenciales.

| Corrida | Entorno | Uso |
| --- | --- | --- |
| `r01` y corridas sin sufijo | VM Debian; las `r01` de S28–S44, en macOS | Desarrollo: dataset de M1. |
| `r02` | VM Debian 13 arm64 | Réplica: mismas etiquetas que `r01`; no suma casos. |
| `r03` | VM Debian 13 arm64 | Escenarios reservados S47 y S48, después de congelar M1. |

## Instalación, ejecución y reproducción

### Requisitos

- **Analizar la evidencia archivada:** Python 3.10 o posterior, sin dependencias.
- **M1, reportes y gráficos:** [uv](https://docs.astral.sh/uv/). Fija Python 3.12 (`.python-version`) y las versiones exactas de scikit-learn y matplotlib (`uv.lock`).
- **Volver a adquirir:** Docker con Docker Compose, Nmap, Nikto 2.6.1 y curl.

### Preparar la VM Debian

Desde la raíz del repositorio, con un usuario que tenga acceso a `sudo`:

```sh
bash lab/setup-debian.sh
exec zsh
```

El script instala Nmap, Nikto, tmux y `batcat`, además de Zsh con autocompletado, sugerencias del historial y resaltado de sintaxis. Nikto no está en los repositorios configurados de la distribución: el script clona la etiqueta `2.6.1` de su repositorio oficial en `~/.local/share/nikto-2.6.1`.

Para usar Zsh también en futuros inicios de sesión, ejecutá `chsh -s /usr/bin/zsh` y volvé a iniciar sesión.

### Reproducir los resultados desde la evidencia archivada

No hace falta levantar el laboratorio. Desde la raíz del repositorio:

```sh
python3 -B -m unittest discover -s parser
python3 -B -m unittest discover -s verification
python3 -B -m parser.normalizar | wc -l                      # 3870 observaciones
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.comparar > results/comparacion-b0-b1.md
python3 -B -m verification.omisiones > results/omisiones.md
python3 -B -m verification.aplicabilidad_cve > results/aplicabilidad-cve.md
```

M1, los reportes y los gráficos:

```sh
uv run python -B -m unittest discover -s ml
uv run python -B -m unittest discover -s reports
uv run python -B -m ml.dataset                               # data/m1-dataset.csv
uv run python -B -m ml.m1 > results/comparacion-m1.md
uv run python -B -m reports.generar 2026-11-27-metodos-http-r03 S47   # y S48
uv run python -B -m ml.graficos                              # results/graficos/*.svg
```

Entre una ejecución y otra, solo cambian las columnas de tiempo de `comparacion-familias.md` y `comparacion-m1.md`. Los tests comparan los archivos versionados con una regeneración. `uv run python -B -m ml.congelado` reescribe `ml/modelo-m1.json`; si el dataset no cambió, el archivo queda idéntico.

### Volver a adquirir una tanda

Cada tanda tiene su script en `scans/`. Levanta los escenarios, escanea, ejecuta los controles y guarda la evidencia en un directorio de corrida nuevo, que todavía no debe existir. Por ejemplo:

```sh
bash scans/adquirir-metodos-http.sh "$PWD" scans/evidencia/$(date +%F)-metodos-http-r04
```

Cada script muestra su uso exacto si se lo ejecuta sin argumentos. Los servicios se publican solo en `127.0.0.1`.

## Alcance y cuidados metodológicos

- Utilizar únicamente sistemas controlados y autorizados del laboratorio.
- Conservar la procedencia de los hallazgos y la evidencia de verificación independiente.
- No tratar automáticamente los casos indeterminados como negativos.
- Separar entrenamiento y prueba por escenarios o configuraciones independientes.
- Evitar filtraciones de información desde las etiquetas de referencia hacia las variables predictivas.
- No versionar credenciales ni información sensible.

## Consigna

La consigna extendida se encuentra en [`docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf`](docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf).
