# TP Final SOR2 — A6-B

## Descripción

Verificación experimental de hallazgos reportados por Nmap y Nikto. El trabajo contrasta los avisos con evidencia técnica complementaria, obtenida por separado del reporte del escáner, y los adjudica como **SUSTENTADO**, **DESCARTADO** o **INDETERMINADO**. Compara la aceptación directa del reporte, la verificación por reglas y un clasificador supervisado.

## Instalación

| Uso | Requisitos |
| --- | --- |
| Revisar la evidencia archivada y ejecutar B0/B1 | Python 3.10 o posterior; los módulos de normalización y verificación usan la biblioteca estándar. No requieren Docker ni los escáneres. |
| Evaluar M1 y generar gráficos y reportes | [uv](https://docs.astral.sh/uv/), Python 3.12 (`.python-version`), scikit-learn 1.9.1 y Matplotlib 3.11.2. Las versiones exactas, incluidas las dependencias indirectas, están en [`uv.lock`](uv.lock). |
| Preparar el laboratorio | Equipo con soporte de virtualización y espacio para la VM, las imágenes de Docker y la evidencia. Como punto de partida para una tanda: 2 vCPU, 4 GB de RAM y 20 GB de disco para la VM; son orientativos y no mínimos medidos. El entorno principal fue Debian 13 arm64; algunas adquisiciones iniciales se hicieron en macOS con OrbStack. |
| Herramientas de adquisición | Docker Engine con el complemento Docker Compose (`docker compose`), Bash, Nmap (7.95 en Debian; 7.98 en las corridas iniciales de macOS), Nikto 2.6.1, curl, OpenSSL y Perl con los módulos que usa Nikto. Las versiones de cada corrida están archivadas en `scans/evidencia/`. |

Para instalar el entorno de análisis desde la raíz del repositorio:

```sh
uv sync --locked
```

Para preparar una VM Debian dedicada, ejecutá [`lab/setup-debian.sh`](lab/setup-debian.sh) con un usuario con acceso a `sudo`. El script instala Docker, Compose, Nmap y Nikto con sus dependencias. También configura Zsh y agrega el usuario al grupo `docker`. Volvé a iniciar sesión antes de usar Docker sin `sudo`.

```sh
bash lab/setup-debian.sh
```

## Herramientas y arquitectura experimental

| Componente | Función |
| --- | --- |
| [`lab/`](lab/) | 48 escenarios en 12 proyectos de Docker Compose, con configuraciones e imágenes versionadas. Los puertos publicados quedan en `127.0.0.1`. |
| [`scans/`](scans/) | Adquisición de reportes de Nmap y Nikto, controles externos y evidencia interna para la referencia. |
| [`parser/`](parser/) | Normalización del XML de Nmap y el JSON de Nikto a JSON Lines. Cada observación conserva su reporte y su ubicación exacta. |
| [`verification/`](verification/) | **B0** acepta el aviso; **B1** aplica reglas técnicas a evidencia externa y confirma, refuta o deriva a revisión. Sus decisiones se comparan con la adjudicación de referencia. |
| [`ml/`](ml/) | **M1** usa regresión logística sobre atributos externos, incluida la decisión de B1. Se compara también una variante sin ese atributo. |
| [`results/`](results/), [`reports/`](reports/) | Tablas de comparación, gráficos y reportes técnicos por escenario. |

## Ejecución y reproducción

### Preparar y consultar el laboratorio

Cada tanda tiene una configuración en `lab/<tanda>/compose.yaml`. Podés comprobarla sin levantar contenedores, por ejemplo:

```sh
docker compose -f lab/nginx-escenarios/compose.yaml config --quiet
```

Los escaneos del TP se adquirieron por tanda dentro del laboratorio aislado. En [`scans/evidencia/`](scans/evidencia/) están los comandos exactos que se ejecutaron, junto con sus reportes originales y los controles de cada escenario. Cada adquisición se archiva en un directorio nuevo, sin sobrescribir la evidencia anterior.

### Regenerar resultados a partir de la evidencia archivada

Desde la raíz del repositorio. Estos comandos regeneran archivos derivados sin levantar el laboratorio ni hacer nuevos escaneos.

```sh
# Normalización (JSON Lines) y recuento
observaciones=$(mktemp "${TMPDIR:-/tmp}/sor2-observaciones.XXXXXXXX")
python3 -B -m parser.normalizar > "$observaciones"
wc -l < "$observaciones"                                   # 3870

# B0/B1, detección inicial y aplicabilidad de CVE
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.comparar > results/comparacion-b0-b1.md
python3 -B -m verification.omisiones > results/omisiones.md
python3 -B -m verification.aplicabilidad_cve > results/aplicabilidad-cve.md

# Dataset, evaluación de M1, gráficos y reportes técnicos
uv run --locked python -B -m ml.dataset
uv run --locked python -B -m ml.m1 > results/comparacion-m1.md
uv run --locked python -B -m ml.graficos
uv run --locked python -B -m reports.generar 2026-11-27-metodos-http-r03 S47
uv run --locked python -B -m reports.generar 2026-11-27-metodos-http-r03 S48
```

Los tiempos de ejecución pueden variar. La prueba `uv run --locked python -B -m unittest ml.test_graficos` compara los cinco SVG con los archivos versionados.

## Datos experimentales

- **48 escenarios (S01–S48):** S01–S27 abarcan cabeceras, identificación, TLS, proxy, listados, recursos públicos y acceso. S28–S46 reúnen cuatro familias: métodos HTTP, ETag con inodo, soft-404 dinámico e identificación de servicios. S47 y S48 están reservados.
- **Evidencia original:** [`scans/evidencia/`](scans/evidencia/) agrupa las corridas. Su raíz registra versiones, configuración e imágenes; cada subdirectorio `S<NN>/` conserva los XML de Nmap, los JSON de Nikto y los controles aplicables. Para cada comando se archivan el comando, la salida estándar, la salida de errores y el código de retorno.
- **3870 observaciones normalizadas:** el [manifiesto del parser](parser/reportes.csv) identifica los reportes que se procesan. Una observación es un registro de un reporte, no una unidad experimental independiente.
- **30 unidades de desarrollo:** [`data/m1-dataset.csv`](data/m1-dataset.csv) contiene una fila por mecanismo × escenario (20 `SUSTENTADO`, 10 `DESCARTADO`). Los avisos repetidos, las afirmaciones ligadas y las réplicas de una corrida no suman unidades.
- **25 unidades de evaluación cruzada:** pertenecen a seis grupos con ambas clases. Las cinco unidades restantes se usan solo para entrenar durante la validación. Las dos unidades reservadas se analizan aparte. El [inventario de condiciones sembradas](data/condiciones-sembradas.csv) sirve para evaluar la detección inicial y tiene otra unidad de análisis: escenario × condición.

## Metodología

Se diseñaron pares con observaciones externas similares para el escáner y comportamientos reales distintos. La [regla de adjudicación](verification/reglas-adjudicacion.md) determina qué hecho se evalúa y qué evidencia permite etiquetarlo. La referencia incorpora configuración efectiva, inventario, archivos o registros internos que B1 no consulta. En métodos HTTP, soft-404 e identificación de servicios también comparte determinados controles externos con B1; la independencia entre ambos procedimientos es parcial.

En la validación cruzada se deja un grupo relacionado afuera por vez para mantener juntos los escenarios de un mismo par. Las unidades indeterminadas no se usan como negativos de entrenamiento. El [modelo congelado](ml/modelo-m1.json) se guardó antes de adquirir S47 y S48; se aplicó a esos escenarios sin reentrenar y sus decisiones se presentan por separado.

## Resultados y limitaciones

### Verificación de hallazgos ya reportados

| Conjunto | Método | Precisión | Recall | F1 | FP | FN | Abstenciones |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Desarrollo (30) | B0 | 0,67 | 1,00 | 0,80 | 10 | 0 | 0 |
| Desarrollo (30) | B1 | 0,87 | 1,00 | 0,93 | 3 | 0 | 3 (10 %) |
| Validación cruzada (25) | B0 | 0,64 | 1,00 | 0,78 | 9 | 0 | 0 |
| Validación cruzada (25) | B1 | 0,84 | 1,00 | 0,91 | 3 | 0 | 2 (8 %) |
| Validación cruzada (25) | M1 | 0,81 | 0,81 | 0,81 | 3 | 3 | 0 |

**M1 no supera a B1 en las 25 unidades evaluadas.** Resuelve dos abstenciones de B1, conserva sus tres falsos positivos y agrega tres falsos negativos de verificación. Sin la decisión de B1 como atributo, su F1 baja a 0,74. La comparación muestra dónde aporta cada enfoque y qué limitaciones conserva. En el reservado S47, B1 se abstuvo y M1 refutó un caso cuya referencia quedó `INDETERMINADO`.

Los controles externos utilizados no bastaron para refutar dos banners falsos y un ETag coherente. La referencia los resolvió con evidencia interna. Esto delimita lo que se pudo determinar con los controles y atributos del estudio.

### Detección inicial y aplicabilidad de CVE

En las 32 unidades del inventario evaluable, los escáneres reportaron las 14 condiciones presentes (recall de detección: 1,00; omisiones: 0). Los tres falsos negativos de M1 fueron rechazos de hallazgos ya reportados. Los conteos de detección y verificación corresponden a unidades distintas.

El [análisis de CVE/CVSS](results/aplicabilidad-cve.md) estudia si un CVE citado aplica al servicio observado. El puntaje CVSS se usa como contexto de severidad; el clasificador no predice criticidad.

**Más detalle:** [informe académico](informe/TPFinal_SOR2_2026_2s_ZarateSantiago.docx), [comparación B0/B1](results/comparacion-familias.md), [evaluación de M1](results/comparacion-m1.md), [omisiones](results/omisiones.md), [gráficos](results/graficos.md) y [reportes reservados](reports/).

## Autores y contexto académico

- **Santiago Zarate:** autor principal y desarrollador.
- **Benjamín Chuquimango:** coautor y director académico.
- **Universidad Nacional de General Sarmiento, 2026.** Trabajo Final de Sistemas Operativos y Redes 2, segundo cuatrimestre de 2026.

La [consigna extendida A6-B](docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf) detalla los entregables de esta fase.

## Estado y licencia

- **Estado:** repositorio institucional privado, en revisión técnica y académica.
- **Licencia:** pendiente de definición.

## Citación

Pendiente de revisión académica y de la decisión sobre publicación.
