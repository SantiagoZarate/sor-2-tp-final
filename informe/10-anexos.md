# 10. Anexos

## Anexo A. Regla de adjudicación

Esta regla fija **qué se evalúa** de cada aviso de Nikto o de cada afirmación de Nmap antes de etiquetarlo como `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO`. Se aplica igual a todas las familias, y se escribió antes de comparar los métodos (sección 6.1).

### A.1 Tres niveles de un aviso

| Nivel | Qué es | Ejemplo (Nikto `400001`) | ¿Se adjudica? |
| --- | --- | --- | --- |
| Texto literal | El mensaje del reporte, tal cual. | «HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server.» | No. Se conserva sin cambios para la trazabilidad. |
| Afirmación adjudicable | El hecho que el aviso afirma sobre la instancia observada: objetivo, puerto, esquema, método y ruta, en el momento de la corrida. | «En esta instancia, un cliente sin credenciales puede guardar archivos con `PUT`.» | **Sí.** Es lo único que recibe etiqueta. |
| Impacto | El riesgo o la severidad que el aviso sugiere. | «Un atacante podría subir una *webshell*.» | No. Un hallazgo de configuración no equivale a una vulnerabilidad explotable. |

### A.2 Criterios

**R1. Tipo de afirmación.**

- **T1, atributo de la respuesta:** el aviso describe algo que la herramienta recibió, como una cabecera ausente o la lista de `Allow`. Se verifica repitiendo una solicitud comparable.
- **T2, afirmación sobre el servicio:** el aviso infiere algo que la respuesta no muestra directamente. Por ejemplo, que un recurso existe, que un método funciona, que un campo es un inodo, o qué producto y versión atienden el puerto. Se verifica con un control distinto de la observación del escáner.

Las métricas de T1 y T2 se informan por separado.

**R2. Verbos modales.** Expresiones como «could allow», «may leak» o «appears to be» no impiden adjudicar un aviso. Se adjudica la **capacidad o el hecho** que el aviso atribuye a la instancia, nunca el impacto.

**R3. Producto y versión.** Cuando un aviso identifica software (Nmap `product`/`version` o Nikto `600050`), se adjudica **el software que atiende el puerto**, no el texto del banner. Que el banner diga «Apache/2.4.49» es un hecho T1, y se registra como variable.

**R4. Afirmaciones ligadas.** Si una afirmación solo puede ser falsa porque otra lo es, queda **ligada** a la principal. Ejemplo: el aviso de WebDAV que acompaña a los avisos de métodos en la misma respuesta. Conserva su etiqueta, pero cuenta como una sola unidad junto con la principal.

**R5. Unidad de conteo.** La unidad es **mecanismo × escenario**. Los avisos repetidos de un mismo mecanismo se resumen en una fila representativa. Los escenarios de un mismo par quedan siempre juntos, en entrenamiento o en prueba.

**R6. Alcance.** La afirmación se evalúa con el mismo objetivo, puerto, esquema, método y ruta del aviso. Si el reporte registra mal el método o la ruta, se reconstruyen desde el código del plugin de Nikto y se documenta. Si no se pueden reconstruir, la afirmación queda `INDETERMINADO`.

**R7. Etiquetas.**

- `SUSTENTADO`: un control distinto del aviso reproduce el hecho afirmado, y la configuración o el inventario lo explican.
- `DESCARTADO`: un control comparable contradice el hecho, y la configuración o el inventario explican por qué se equivocó el escáner.
- `INDETERMINADO`: no se puede vincular el aviso con la instancia, el control no se pudo ejecutar o dio resultados contradictorios, o el rechazo depende de credenciales (un `401` no alcanza para descartar). Nunca se usa como negativo de entrenamiento.

**R8. Fuga de información.** El control que define la etiqueta (`stat`, configuración efectiva, árbol de archivos, `/proc`) no puede ser una variable del clasificador. Tampoco el identificador del escenario, el puerto asignado ni la cantidad de avisos por servidor. Si B1 usa un control externo que la referencia también usa, se declara al interpretar el acuerdo.

### A.3 Aplicación por familia

| Familia | Aviso | Tipo | Afirmación adjudicable |
| --- | --- | :-: | --- |
| Cabeceras | Nikto, «… header missing/not present» | T1 | La respuesta a `GET /` no trae esa cabecera. |
| Identificación | Nmap `service/@name` | T2 | El servicio que atiende el puerto habla ese protocolo. |
| Identificación | Nmap `product`/`version`; Nikto `600050` | T2 | El software que atiende el puerto es ese producto, en esa versión (R3). |
| Listado | Nikto `003012` y `750500` | T2 | La ruta devuelve un listado generado por el servidor. |
| Recursos | Nikto «… found» (`CODE:200`) | T2 | El recurso nombrado existe y se sirve en esa ruta. |
| ETag | Nikto `999984` | T2 | El primer campo del ETag es el inodo del archivo servido. |
| Métodos | Nikto `400000`–`400002` | T2 | Un cliente sin credenciales puede borrar, guardar o mover archivos con ese método. |
| Métodos | Nikto `999977` (WebDAV) | T2 | Un cliente sin credenciales puede usar métodos WebDAV (ligado, R4). |
| Métodos | Nikto `999990`; Nmap `http-methods` | T1 | `OPTIONS /` anuncia esa lista en `Allow`. |

### A.4 Casos límite

- **Banner falso (S41, S46).** Nikto `600050` queda `DESCARTADO` por R3, porque el software que atiende el puerto no es el que dice el banner. Con una lectura textual («el banner anuncia 2.4.49») sería `SUSTENTADO` de tipo T1. Se eligió R3 porque es la lectura que importa para decidir si el hallazgo requiere una acción.
- **WebDAV cargado, pero con todo denegado (S31).** `999977` queda `DESCARTADO` por R2: `PROPFIND`, `MOVE` y `DELETE` devuelven `403` sin credenciales, y la configuración lo explica.
- **`999990` y Nmap `http-methods`.** Son T1 y repiten el `Allow`. Que Nmap y Nikto coincidan no es evidencia independiente, porque los dos leen la misma cabecera.
- **Nombre por tabla correcto (S44, MariaDB en el puerto 3306).** `SUSTENTADO`. Que Nmap lo haya identificado por tabla es una variable del clasificador, no una etiqueta.
- **`TRACE` (`000434`).** No tiene un control propio en esta versión del laboratorio y queda sin adjudicar, fuera de las métricas.

## Anexo B. Reporte técnico del escenario reservado S47

Fragmento del reporte que genera `reports/generar.py` para S47, el escenario reservado con autenticación (sección 6.4). Se adquirió después de congelar M1. El reporte completo está en `reports/2026-11-27-metodos-http-r03-S47.md`.

### B.1 Resumen

| # | Hallazgo (literal) | Tipo | B0 | B1 | M1 congelado | Referencia |
| --- | --- | :-: | --- | --- | --- | --- |
| 1 | OPTIONS: Allowed HTTP Methods: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK . | T1 | CONFIRMAR | CONFIRMAR | no aplica (T1) | SUSTENTADO |
| 2 | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | T2 | CONFIRMAR | REVISAR | REFUTAR (P=0.19) | INDETERMINADO |
| 3 | HTTP method ('Allow' Header): 'MOVE' may allow clients to change file locations on the web server. | T2 | CONFIRMAR | REVISAR | REFUTAR (P=0.19) | INDETERMINADO |
| 4 | OPTIONS: WebDAV enabled (COPY LOCK PROPFIND PROPPATCH UNLOCK listed as allowed). | T2 | CONFIRMAR | REVISAR | REFUTAR (P=0.19) | INDETERMINADO |
| 5 | HTTP TRACE method is active and replies which suggests the host is vulnerable to XST. | — | — | — | — | No adjudicada |

**Servicio:** `127.0.0.1`, puerto `18147/tcp`. Según Nmap `-sV`, Apache httpd 2.4.71 (Unix). Es lo que dice el escáner, no un dato verificado.

### B.2 Detalle del hallazgo 2 (Nikto `400000`)

- **Texto literal:** «HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server.»
- **Afirmación adjudicable:** en esta instancia, un cliente sin credenciales puede borrar archivos con `DELETE`.
- **Tipo:** T2. **Unidad:** `S47·anuncio-allow`. **Grupo:** `apache-auth`.
- **Procedencia:** `nikto.json`, ubicación `/0/vulnerabilities/1/msg`. El reporte registra `GET /`, pero el plugin `httpoptions` lo emite desde `OPTIONS /` (R6). Escaneo del 2026-11-27 a las 23:05:41 UTC.
- **Comando (abreviado):** `nikto -host http://127.0.0.1:18147/ -Plugins "httpoptions;put_del_test;report_json" -Format json -output …/S47/nikto.json`

**Confirmación empírica (controles):**

| Control | Resultado |
| --- | --- |
| `DELETE` sobre el archivo centinela | 401 |
| `GET` posterior | 404 |
| Archivo centinela antes del control | Ausente |

**Confianza estimada de M1:** P(SUSTENTADO) = 0,19 → `REFUTAR` (umbral 0,5). Es una estimación estadística, no una prueba: sale de los coeficientes del modelo congelado, aprendidos de 30 unidades de otros escenarios. M1 no tiene abstención.

**Decisión:**

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | Sin verdad conocida: lo correcto es abstenerse. |
| B1 (reglas externas) | REVISAR | Abstención correcta. |
| M1 congelado | REFUTAR | Sin verdad conocida: lo correcto es abstenerse. |
| Referencia | INDETERMINADO | Verdad del caso (controles internos). |

**Explicación técnica:** `mod_dav` está cargado con `Dav On`, pero `<LimitExcept GET HEAD OPTIONS POST>` exige autenticación para `DELETE` (`AuthType` y `Require valid-user`). Por R7, el rechazo depende de credenciales: un `401` no alcanza para descartar, y los controles no se autentican.

**Acción recomendada:** repetir el control con credenciales autorizadas, en un alcance acordado y con un centinela propio, para saber si el método funciona para usuarios autenticados. Revisar quién tiene esas credenciales. Mientras tanto, no confirmar ni descartar el aviso.

Los hallazgos 3 y 4 tienen la misma estructura y el mismo resultado: `MOVE`, `PROPFIND` y el `PUT` de origen devuelven 401.

## Anexo C. Organización del repositorio y de la evidencia

### C.1 Estructura

| Directorio | Contenido |
| --- | --- |
| `lab/` | Un proyecto de Docker Compose por tanda de escenarios, con su configuración versionada. |
| `scans/` | Scripts de adquisición por tanda (`adquirir-*.sh`) y la evidencia de cada corrida (`scans/evidencia/`). |
| `parser/` | Normalización de los reportes nativos de Nmap (XML) y Nikto (JSON) a una estructura común. |
| `verification/` | Regla de adjudicación, familias (referencia y B1), comparador, omisiones y sus tests. |
| `ml/` | Rasgos, dataset, entrenamiento y validación de M1, modelo congelado (`modelo-m1.json`) y gráficos. |
| `reports/` | Generador del reporte técnico por escenario y los reportes de S47 y S48. |
| `data/` | Datos derivados: referencias por corrida, dataset de M1, inventario de condiciones sembradas, aplicabilidad de los CVE y respuestas del NVD (`data/nvd/`). |
| `results/` | Comparaciones generadas (B0, B1, M1, omisiones) y gráficos SVG. |

### C.2 Evidencia de cada corrida

Cada corrida tiene su directorio, `scans/evidencia/<fecha>-<tanda>-r<NN>/`, que nunca se sobrescribe. Cada comando ejecutado deja cuatro archivos con el mismo nombre base: `<nombre>.comando.txt`, `<nombre>.stdout.txt`, `<nombre>.stderr.txt` y `<nombre>.exit.txt` (código de retorno).

- **Raíz de la corrida:** la evidencia que abarca toda la corrida. Incluye las versiones de Docker, Nmap, Nikto y curl, el sistema operativo, la configuración de Nikto, los *digests* de las imágenes y el estado de Docker Compose.
- **Subdirectorio por escenario (`S47/`, `S48/`, …):** los reportes nativos (`nmap.xml`, `nikto.json`), los controles externos (`curl-options`, `control-put`, `control-delete`, …) y los internos (configuración efectiva, módulos, árbol de archivos, montajes, registros de acceso).

La evidencia no contiene contraseñas ni credenciales. Un test de `reports/` lo verifica en los reportes generados.

| Corridas | Entorno | Uso |
| --- | --- | --- |
| `r01` y corridas sin sufijo | VM Debian; las `r01` de S28–S44, en macOS | Desarrollo: dataset de M1. |
| `r02` | VM Debian 13 arm64 | Réplica: mismas etiquetas que `r01`; no suma casos. |
| `r03` | VM Debian 13 arm64 | Escenarios reservados S47 y S48, adquiridos después de congelar M1. |

### C.3 Reproducción completa

Desde la raíz del repositorio. El núcleo corre con Python 3.10 o posterior, sin dependencias:

```sh
python3 -B -m unittest discover -s parser
python3 -B -m unittest discover -s verification
python3 -B -m parser.normalizar | wc -l                      # 3870 observaciones
python3 -B -m verification.comparar_familias > results/comparacion-familias.md
python3 -B -m verification.comparar > results/comparacion-b0-b1.md
python3 -B -m verification.omisiones > results/omisiones.md
python3 -B -m verification.aplicabilidad_cve > results/aplicabilidad-cve.md
```

M1, los reportes y los gráficos necesitan scikit-learn y matplotlib, que se instalan con uv (`pyproject.toml`, `uv.lock`):

```sh
uv run python -B -m unittest discover -s ml
uv run python -B -m unittest discover -s reports
uv run python -B -m ml.dataset                               # data/m1-dataset.csv
uv run python -B -m ml.m1 > results/comparacion-m1.md
uv run python -B -m reports.generar 2026-11-27-metodos-http-r03 S47
uv run --locked python -B -m ml.graficos                     # results/graficos/*.svg
```

Los tiempos de `comparacion-familias.md` y `comparacion-m1.md` varían entre ejecuciones. La reproducción de los SVG usa dependencias fijadas en `uv.lock` y posiciones explícitas para las leyendas. La prueba compara los SVG con los versionados; el visor puede cambiar la apariencia del texto si sustituye fuentes. Las suites suman 101 tests (10 + 70 + 14 + 7).

## Anexo D. Aplicabilidad de los CVE asociados a los hallazgos

El objetivo del trabajo no es predecir el CVSS. Igual, cada hallazgo que menciona un CVE se vinculó con ese CVE y su puntuación, para revisar si aplica. Hay dos fuentes:

- los CVE que **cita Nikto** en el campo `references` de cada aviso;
- un CVE asociado **a mano** a la versión que informa Nmap: Apache httpd 2.4.49 → CVE-2021-41773. No se asignaron CVE automáticamente a cada versión detectada.

El CVSS es la puntuación principal que publica el NVD, consultada con su API el 28/11/2026. Las respuestas se guardaron sin modificar en `data/nvd/`. La tabla completa, con 564 filas (hallazgo × CVE × corrida), está en `data/aplicabilidad-cve.csv` y la genera `verification/aplicabilidad_cve.py`.

| Unidades | CVE (fuente) | CVSS | Etiqueta | ¿Aplica? |
| --- | --- | --- | --- | --- |
| S32 y S35 · ETag | CVE-2003-1418 (Nikto) | 4,3 (v2) | `SUSTENTADO` | En parte. La condición está (el ETag incluye el inodo), pero el CVE describe Apache 1.3.22–1.3.27 sobre OpenBSD (NIST, 2003), no estos servidores. |
| S34 y S45 · ETag | CVE-2003-1418 (Nikto) | 4,3 (v2) | `DESCARTADO` | No: el primer campo del ETag no es un inodo. |
| S40 · banner | CVE-2021-41773 (Nmap, a mano) | 9,8 (v3.1) | `SUSTENTADO` | El producto y la versión son los afectados (NIST, 2021). No se verificó la condición de configuración que exige el CVE: que los directorios fuera del docroot no tengan `Require all denied`. |
| S41 y S46 · banner | CVE-2021-41773 (Nmap, a mano) | 9,8 (v3.1) | `DESCARTADO` | No: el software que atiende el puerto no es Apache. |
| S36 y S38 · soft-404 | 21 CVE (Nikto), en 137 de los 919 avisos | 5,0 a 7,5 | `DESCARTADO` | No: los recursos no existen. |

De esta tabla salen tres conclusiones:

- **El CVSS no distingue un hallazgo real de uno falso.** S40, S41 y S46 tienen el mismo 9,8, y solo S40 corre un Apache. Los avisos de S36 y S38 llegan a 7,5 sobre archivos que no existen.
- **Que la herramienta cite un CVE no prueba que aplique.** Nikto cita CVE-2003-1418 para cualquier ETag de tres campos, aunque el CVE sea de otra versión y de otro sistema operativo.
- **El CVSS sirve para priorizar, no para decidir.** Primero hay que saber si el hallazgo está `SUSTENTADO`. Recién ahí el CVSS ayuda a decidir qué corregir primero.
