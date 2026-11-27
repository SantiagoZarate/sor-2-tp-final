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
  - **Por qué importan:** esos seis casos son donde M1 tiene que mostrar si aporta algo. M1 no corrige ninguno de los tres errores (ver [M1: estado](#m1-estado)).
- **M1 (primera versión):** hecho; ver [M1: estado](#m1-estado). `reports/` e `informe/` siguen vacíos. La comparación vieja de S01–S27 ([`comparacion-b0-b1.md`](../results/comparacion-b0-b1.md), generada por `verification/comparar.py`) todavía no está integrada con `comparar_familias.py`.

## Reproducir

Desde la raíz, con Python 3.10+ y sin dependencias:

```sh
python3 -B -m unittest discover -s parser
python3 -B -m unittest discover -s verification
python3 -B -m parser.normalizar | wc -l                      # 3870 observaciones (8 de r03)
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.comparar > results/comparacion-b0-b1.md
```

M1 necesita scikit-learn, instalado con uv (`pyproject.toml`, `uv.lock`, Python 3.12 fijado en `.python-version`):

```sh
uv run python -B -m unittest discover -s ml
uv run python -B -m ml.dataset                               # escribe data/m1-dataset.csv
uv run python -B -m ml.m1 > results/comparacion-m1.md
uv run python -B -m ml.congelado                             # reescribe ml/modelo-m1.json (no cambia si el dataset no cambia)
uv run python -B -m unittest discover -s reports
uv run python -B -m reports.generar 2026-11-27-metodos-http-r03 S47   # y S48: reports/<corrida>-<escenario>.md
```

Lo único que cambia entre corridas son las columnas de tiempo de `comparacion-familias.md` y `comparacion-m1.md`.

## Arquitectura

- **Parser:** [`parser/normalizar.py`](../parser/normalizar.py) convierte en JSON Lines los reportes nativos listados en [`parser/reportes.csv`](../parser/reportes.csv). Clasifica los avisos por ID de Nikto (`AVISOS_NIKTO`). En los XML de Nmap, la columna `campos_nmap` decide si también `service/@name` se toma como afirmación.
- **Familias:** cada [`verification/familias/<familia>.py`](../verification/familias/INTERFAZ.md) implementa la misma interfaz:
  - `afirmaciones()` define qué se adjudica, con su tipo, grupo, unidad y ligadura;
  - `adjudicar()` arma la referencia con controles internos (`stat`, `/proc`, configuración, árbol, registros) y escribe `data/<corrida>-referencias.csv`;
  - `b1()` decide **solo** con evidencia externa archivada; los tests auditan qué archivos lee.
- **Comparador:** [`verification/comparar_familias.py`](../verification/comparar_familias.py) decide B0 y B1 antes de leer la referencia. Informa métricas por unidad (lectura principal), por familia, por corrida y por afirmación (solo descriptivo). `metricas()` acepta cualquier método cuya decisión esté en `fila[<método en minúsculas>]`.
- **M1:** [`ml/rasgos.py`](../ml/rasgos.py) calcula 31 rasgos externos reutilizando los lectores de B1; [`ml/dataset.py`](../ml/dataset.py) arma una fila por unidad con pliegue familia × grupo; [`ml/m1.py`](../ml/m1.py) entrena y genera el reporte. [`ml/test_m1.py`](../ml/test_m1.py) audita columnas prohibidas y archivos leídos.

## M1: estado

Primera versión en [`results/comparacion-m1.md`](../results/comparacion-m1.md). Decisiones tomadas con el usuario:

- **Datos:** sin S01–S27, porque son de otras familias y todas SUSTENTADO. Una fila por unidad (30: 20 S y 10 D).
- **Validación:** se deja afuera un grupo por vez, con la clave **familia × grupo** (`grupo` se repite entre familias). Hay 6 pliegues de prueba con 25 unidades; ETag Apache, soft-404 Nginx y MariaDB solo entrenan.
- **Modelo:** `LogisticRegression(class_weight="balanced", C=1.0)` con umbral 0,5 y sin abstención, más la ablación `M1-sin-B1`.
- **No se agregaron rasgos para el banner falso:** S41 y S46 están en el mismo pliegue, así que al probarlo el entrenamiento no tiene ningún banner falso. Agregar rasgos después de ver los fallos sería ajustar sobre la prueba. Queda como trabajo futuro, y requiere otro grupo independiente de banner falso.
- **`INDETERMINADO` no entra al entrenamiento:** M1 es binario y un caso `INDETERMINADO` no tiene verdad conocida. Cargarlo como DESCARTADO viola la Actividad 5, y un modelo de tres clases con tan pocos casos aprendería a reconocer escenarios raros. `ml/dataset.py` y `comparar_familias.metricas()` ya lo excluyen.
  - **No es obligatorio tener casos:** la consigna pide asignar una de las tres etiquetas a cada caso, no que haya de las tres. La "fracción indeterminada" de la Actividad 7 es la abstención de los métodos (`REVISAR` de B1), que ya se mide.
  - **Estado actual:** S28–S46 no produjo ninguno. El único del proyecto es la atribución del frontal en S13 (`data/2026-11-21-s13-atribucion-revision.csv`), que no entra a la comparación. Si no se agregan casos, documentarlo en las limitaciones del informe.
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

## Siguiente paso: Actividad 8 (plan aprobado por el usuario)

La consigna (página 5) pide:

- un generador de reportes con hallazgo, servicio, procedencia, comprobaciones, decisión, explicación técnica y acciones recomendadas;
- distinguir la confianza estimada del modelo de una confirmación empírica;
- al menos un reporte reproducible sobre un **escenario reservado**.

Ninguno de S28–S46 sirve como reservado: todos se usaron para diseñar los rasgos y para entrenar o probar M1. El usuario eligió **adquirir escenarios nuevos (r03) con M1 ya congelado**. Hay que avanzar en este orden y mostrarle al usuario el resultado de cada paso antes de seguir:

1. **Congelar M1 (hecho):** [`ml/congelado.py`](../ml/congelado.py) escribe [`ml/modelo-m1.json`](../ml/modelo-m1.json); [`ml/test_congelado.py`](../ml/test_congelado.py) comprueba que reproduce `predict_proba` y que el archivo coincide con reentrenar sobre el dataset actual.
   - Entrenarlo con las 30 unidades y guardar columnas, coeficientes e intercepto en `ml/modelo-m1.json`. Se usa JSON y no `pickle` para que sea legible.
   - Hacer el commit **antes** de levantar r03: su fecha prueba que el modelo no vio el escenario.
   - Un test comprueba que el JSON reproduce las probabilidades de `LogisticRegression`.
2. **Laboratorio S47/S48 (hecho)** en `lab/metodos-http/`, probado en el Mac con OrbStack. En S48, OPTIONS tiene que estar en `limit_except`; si no, el anuncio también da 403. S48 repite en Nginx el mecanismo de S31 (regla de acceso), así que no es inédito, pero sí es un grupo independiente:

   | ID | Servidor | Configuración | Anuncio | Control sin credenciales | Etiqueta esperada |
   | --- | --- | --- | --- | --- | --- |
   | S47 | Apache | Como S30, más `<LimitExcept GET HEAD OPTIONS POST>` con `AuthType Basic` y `Require valid-user` | Mismo `Allow` WebDAV | `401` | `INDETERMINADO` (R7: un 401 no alcanza para descartar) |
   | S48 | Nginx | `dav_methods PUT DELETE` más `limit_except GET { deny all; }` | `Allow` con PUT y DELETE | `403` | `DESCARTADO` (mecanismo nuevo: en S29 falta el módulo; acá lo bloquea una regla de acceso) |

   - **Credenciales:** el `htpasswd` de S47 se genera al arrancar el contenedor con una contraseña aleatoria que no se guarda. Los controles nunca se autentican.
   - **Puertos:** seguir la convención (18147, 18148).
3. **Adquisición r03 (hecho):** corrida `2026-11-27-metodos-http-r03` en la VM (directorio `~/sor2-r03.uqdjmt09`), salida 0. S47: Nikto da los mismos 5 avisos de anuncio que S31 y los controles dan 401. S48: los mismos 3 avisos que S29 y los controles dan 403. En ninguno se escribió nada. La ejecución completa quedó en `adquisicion.*`, en la raíz de la corrida.
   - Parametrizar `scans/adquirir-metodos-http.sh` para que acepte la lista de escenarios, sin cambiar r01 ni r02.
   - Correrlo en la VM como corrida `2026-11-27-metodos-http-r03` (o con la fecha del día). Traer la evidencia a `scans/evidencia/` y agregar los reportes a `parser/reportes.csv`.
4. **Integración (hecho):** `metodos_http.RESERVADAS` marca r03. `comparar_familias` deja las métricas de desarrollo sin cambios y agrega las secciones «Escenarios reservados» y «Afirmaciones INDETERMINADO». `ml/dataset.construir()` excluye r03 y `construir(reservadas=True)` lo devuelve. `ml/m1.py` evalúa el JSON congelado sobre S47 y S48. Resultado: S47 (INDETERMINADO): B0 confirma, B1 se abstiene y M1 refuta con P=0,19. S48 (DESCARTADO): B0 se equivoca, B1 y M1 aciertan (P=0,12). Plan original:
   - En `verification/familias/metodos_http.py`, agregar la corrida, S47 y S48 a `CORRIDAS` y `GRUPOS` (grupos nuevos, p. ej. `apache-auth` y `nginx-limit`) y un CSV en `REFERENCIAS`.
   - Comprobar que `adjudicar()` y `verificar_operacion()` den `INDETERMINADO` ante un `401` (R7) y escribir las referencias.
   - En `ml/dataset.py`, excluir las corridas reservadas, con un test que lo verifique.
   - En `comparar_familias`, mostrar los `INDETERMINADO` aparte: B0 confirma, B1 debería abstenerse y M1 decide igual.
5. **Generador `reports/generar.py` (hecho):** genera [`S47`](../reports/2026-11-27-metodos-http-r03-S47.md) y [`S48`](../reports/2026-11-27-metodos-http-r03-S48.md). Funciona con las cuatro familias y también con `python3` sin scikit-learn. Limitación: la lista «control → resultado» de la confirmación empírica se arma con el patrón de métodos HTTP; en las otras familias remite a la explicación técnica. Plan original:
   - Se invoca con `uv run python -B -m reports.generar <corrida> <escenario>` y escribe `reports/<corrida>-<escenario>.md`, de forma determinista.
   - Cubre cada observación del escenario, incluidas las excluidas (marcadas con su motivo), con:
     - **Hallazgo:** texto literal y afirmación adjudicable.
     - **Servicio:** activo, puerto y producto.
     - **Procedencia:** herramienta, reporte nativo, ubicación y comando.
     - **Comprobaciones:** controles externos de B1 y controles internos de la referencia, con enlaces a la evidencia.
     - **Decisión:** B0, B1, M1 congelado y referencia.
     - **Explicación técnica:** el motivo de la referencia.
     - **Acciones recomendadas:** una tabla familia × etiqueta (p. ej., para `INDETERMINADO`, repetir el control con credenciales autorizadas).
   - La **confianza de M1** ("P(SUSTENTADO)=0,xx: estimación estadística, no prueba") y la **confirmación empírica** ("control X → resultado Y") van en secciones separadas.
   - Ejemplo completo: los reportes de S47 y S48.

**Después:**

- el informe académico (`informe/`) y el `README.md` con instalación y reproducción (entregables de la Fase 1, página 5);
- integrar S01–S27 (`comparar.py`) con `comparar_familias.py`;
- como opcional, M1 con S01–S27 como positivos solo en entrenamiento.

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
