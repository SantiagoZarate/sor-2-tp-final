# Handoff — TP Final SOR2 A6-B (al 2026-11-27)

Punto de entrada para una sesión nueva. Se trabaja **en español** y paso a paso: el usuario está aprendiendo pentesting y ML y prefiere entender cada decisión antes de implementarla.

## Qué es el TP

Hay que verificar los avisos de Nmap y Nikto con evidencia independiente, etiquetarlos como `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO`, y comparar tres métodos sobre los mismos casos: **B0** (aceptar todo), **B1** (reglas técnicas explícitas) y **M1** (un clasificador supervisado sencillo). No se trata de predecir la severidad CVSS. Leé primero la [consigna](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf), sobre todo las Actividades 4 a 8 (páginas 3–5), y [`AGENTS.md`](../AGENTS.md), que fija las reglas de evidencia para cada adquisición.

## Estado

- **Rama:** `ampliacion-escenarios-refutables`, por delante de `main` (ver `git log main..HEAD`). El árbol de trabajo está limpio, la rama no está subida y no hay PR.
- **Escenarios:** el laboratorio tiene S01–S46. Hasta S27 todos los avisos adjudicados (23) son `SUSTENTADO`. Las tandas S28–S46 se diseñaron para que la **heurística del escáner** falle en un escenario y acierte en su par, y son las que dan los primeros `DESCARTADO`.

  | Familia | Escenarios | Mecanismo del error |
  | --- | --- | --- |
  | [Métodos HTTP](escenarios-metodos-http.md) | S28–S31 | Nikto y Nmap solo leen `Allow`. |
  | [ETag con inodo](escenarios-etag-inodos.md) | S32–S35, S45 | Cualquier ETag de 3 campos se toma como inodo. |
  | [Soft-404 dinámico](escenarios-soft404-dinamico.md) | S36–S39 | Un token por solicitud rompe la comparación de hash. |
  | [Identificación](escenarios-identificacion-servicios.md) | S40–S44, S46 | Nombre deducido de la tabla de puertos; banner `Server` falso. |

- **Corridas:** cada familia tiene dos. `r01` (`2026-11-26-*-r01`) se hizo en Docker sobre macOS y `r02` (`2026-11-27-*-r02`) en la VM Debian. `r02` reproduce `r01` y agrega S45 y S46, los negativos difíciles. Una réplica no suma grupos independientes.
- **Regla de adjudicación:** está en [`verification/reglas-adjudicacion.md`](../verification/reglas-adjudicacion.md). Se adjudica la afirmación sobre la instancia, nunca el impacto. T1 (atributo de la respuesta) se separa de T2 (inferencia sobre el servicio). La unidad es mecanismo × escenario, y las afirmaciones ligadas no suman unidades.
- **Docente:** se le envió la [consulta](consulta-profesor-m1.md) para validar esa regla, en especial el caso de Nikto `600050` con banner falso. **Todavía no respondió.** Si cambia la regla, solo hay que regenerar las referencias.
- **Resultado actual:** [`results/comparacion-familias.md`](../results/comparacion-familias.md), con 30 unidades T2.

  | | Precisión | Recall | F1 | FP | Abstención |
  | --- | --- | --- | --- | --- | --- |
  | B0 | 0,67 | 1,00 | 0,80 | 10 | 0 % |
  | B1 | 0,87 | 1,00 | 0,93 | 3 | 10 % |

  - **Errores de B1:** `S41·banner` y `S46·banner` (banner Apache falso) y `S45` (ETag con tamaño y mtime reales). En los tres, la evidencia externa coincide con el escáner.
  - **Abstenciones:** `S36` y `S38` (reserva con token) y `S43` (servicio mudo en 3306).
  - **Por qué importan:** esos seis casos son donde M1 tiene que mostrar si aporta algo.
- **Sin hacer:** `ml/`, `reports/` e `informe/` están vacíos. La comparación vieja de S01–S27 ([`comparacion-b0-b1.md`](../results/comparacion-b0-b1.md), generada por `verification/comparar.py`) todavía no está integrada con `comparar_familias.py`.

## Reproducir

Desde la raíz, con Python 3.10+ y sin dependencias:

```sh
python3 -B -m unittest discover -s parser
python3 -B -m unittest discover -s verification
python3 -B -m parser.normalizar | wc -l                      # 3862 observaciones
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.comparar > results/comparacion-b0-b1.md
```

Lo único que cambia entre corridas es la columna de tiempo de B1 en `comparacion-familias.md`.

## Arquitectura

- **Parser:** [`parser/normalizar.py`](../parser/normalizar.py) convierte en JSON Lines los reportes nativos listados en [`parser/reportes.csv`](../parser/reportes.csv). Clasifica los avisos por ID de Nikto (`AVISOS_NIKTO`). En los XML de Nmap, la columna `campos_nmap` decide si también `service/@name` se toma como afirmación.
- **Familias:** cada [`verification/familias/<familia>.py`](../verification/familias/INTERFAZ.md) implementa la misma interfaz:
  - `afirmaciones()` define qué se adjudica, con su tipo, grupo, unidad y ligadura;
  - `adjudicar()` arma la referencia con controles internos (`stat`, `/proc`, configuración, árbol, registros) y escribe `data/<corrida>-referencias.csv`;
  - `b1()` decide **solo** con evidencia externa archivada; los tests auditan qué archivos lee.
- **Comparador:** [`verification/comparar_familias.py`](../verification/comparar_familias.py) decide B0 y B1 antes de leer la referencia. Informa métricas por unidad (lectura principal), por familia, por corrida y por afirmación (solo descriptivo).

## Siguiente paso: M1 (Actividades 6 y 7)

1. **Datos:** las afirmaciones T2 de `comparar_familias.evaluar()`, con su etiqueta. Se excluyen las `INDETERMINADO` (no hay ninguna) y las T1. Las 23 de S01–S27 pueden agregarse como positivos, pero son de otras familias.
2. **Unidad de entrenamiento y prueba:** una fila representativa por unidad, o pesos por unidad. Sin esto, los 919 avisos por escenario de soft-404 dominan todo.
3. **Validación:** dejar afuera un grupo entero por vez. Tienen ambas clases seis grupos: métodos Nginx (S28/S29), métodos Apache (S30/S31), ETag app-python (S34/S35/S45), soft-404 Python (S38/S39), banner Apache (S40/S41/S46) y puerto 3306 (S42/S43). Los grupos de una sola clase (ETag Apache, soft-404 Nginx, MariaDB) van solo a entrenamiento o se reportan aparte. Antes de publicar una métrica, comprobar que el pliegue de prueba tenga ambas clases.
4. **Variables permitidas** (las vería un revisor real desde afuera): familia, `id_nikto`, campo de Nmap, `method` y `conf` de Nmap, coincidencia Nmap-Nikto, versión HTTP y cabeceras de la sonda, coherencia del ETag con `Content-Length`/`Last-Modified`, si el cuerpo cambia entre dos GET iguales, estado frente a una ruta aleatoria, si la sonda TCP obtuvo respuesta, y la decisión de B1 como variable.
5. **Variables prohibidas** (regla R8): escenario, puerto, grupo, unidad, corrida, cantidad de avisos por host, nombres internos y todo lo que use `adjudicar()`.
6. **Modelo y reporte:** regresión logística o un árbol poco profundo de scikit-learn. Reportar por pliegue, junto a B0 y B1 sobre los mismos casos, con precisión, recall, FP, FN, F1, fracción de abstención y tiempo. Con tan pocos grupos, presentarlo como **evaluación preliminar** y documentar la insuficiencia sin forzar resultados (Actividad 6).
7. **Después:** el generador de informes de la Actividad 8 (`reports/`, con un escenario reservado) y el informe académico (`informe/`).

## Laboratorio y VM

- **Acceso a la VM:** `ssh santiago@192.168.64.6` por clave (`~/.ssh/id_ed25519`). Es Debian 13 arm64, con Docker 29, Compose v5, Nmap 7.95 y Nikto 2.6.1 en `~/.local/share/nikto-2.6.1/program/nikto.pl`, sin wrapper en el PATH. No hay `rsync`.
- **Directorio de trabajo de r02:** `~/sor2-r02.hNo3hTQh`, con `lab/`, `scans/` y `bin/nikto`.
- **Copias a la VM:** usar `COPYFILE_DISABLE=1 tar --no-xattrs -czf - … | ssh … tar -xzf -`. Sin eso viajan archivos `._*` de macOS; en r02 pasó, sin efecto, y está documentado.
- **Scripts:** `scans/adquirir-*.sh` corren en macOS y en Debian. Las rutas de Nikto y Nmap se pasan con variables `NIKTO_*` y `NMAP_*`. Cada corrida va a un directorio nuevo; la evidencia se trae a `scans/evidencia/<corrida>/` y se agrega al manifiesto.
- **Docker en el Mac:** es OrbStack, que hay que levantar con `orb start`. Tiene contenedores de otros proyectos (`supabase_*`): no tocarlos.

## Cuidados

- **Credenciales:** no guardarlas en el repo ni en la evidencia. Por eso el registro de MariaDB (S44) no se capturó.
- **Contraseña de la VM:** quedó escrita en el chat de la sesión anterior; conviene cambiarla. El acceso por clave ya no la necesita.
- **Tamaño de los CSV de soft-404:** pesan ~1,8–1,9 MB cada uno. Si molestan, se pueden resumir por unidad.
- **Historial:** el [handoff histórico](handoff.md) y el [plan de ampliación](plan-ampliacion-dataset.md) explican decisiones anteriores (S01–S27, ejercicio del proxy S12/S13).
