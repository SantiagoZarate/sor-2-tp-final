# Soft-404 con contenido dinámico: S36–S39

**Resultado:** la hipótesis se confirmó. Con la misma configuración de Nginx y el mismo fallback, una portada con un token por solicitud hizo que Nikto informara **919 recursos inexistentes como encontrados** (`S36`). La misma portada con un valor fijo produjo **cero** (`S37`). En el grupo Python, la app con un catch-all `200` y token CSRF dio los mismos 919 avisos de rutas; 2 de ellos corresponden a archivos que existen de verdad y 917 no (`S38`). Con `404` real, solo quedaron esos 2 (`S39`). Es la primera tanda con candidatos a `DESCARTADO`. La adjudicación de abajo es una **propuesta**: todavía no se incorporó a `data/`.

## Corrida

- Evidencia: [`scans/evidencia/2026-11-26-soft404-dinamico-r01/`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/), generada con [`scans/adquirir-soft404-dinamico.sh`](../scans/adquirir-soft404-dinamico.sh). Se corrió en macOS con OrbStack, no en la VM Debian de las tandas anteriores. Las marcas UTC son del 2026-11-27 03:02–03:05; el nombre de la corrida sigue la fecha asignada.
- Nikto 2.6.1 de Homebrew, sin modificar, con la base nativa `db_tests` completa ([SHA-256 de los insumos](../scans/evidencia/2026-11-26-soft404-dinamico-r01/insumos.stdout.txt)) y la [configuración temporal](../scans/evidencia/2026-11-26-soft404-dinamico-r01/nikto.conf.txt) (`@@DEFAULT=tests;report_json`, `CHECKMETHODS=GET`, `UPDATES=no`). Comando por escenario (puerto 18136–18139):

```
nikto -config <tmp>/nikto.conf -host http://127.0.0.1:18136/ -Add-header 'Host: 127.0.0.1:18136' \
  -nocheck -nointeractive -nolookup -nossl -Platform nix -Plugins 'tests;report_json' -Tuning 2 \
  -useragent SOR2-Nikto-soft404 -timeout 5 -Format json -output S36/nikto.json
```

- Alcance: `-Tuning 2` selecciona [698 reglas, 270 de ellas solo con `CODE:200`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/pruebas-en-alcance.stdout.txt). Con la expansión de variables (`@CGIDIRS`, etc.), fueron unas 2050 solicitudes por escenario (1639 en `S39`). No se usaron `-404code` ni `-404string`.
- Imágenes: `nginx:1.30.7-alpine` y `python:3.14-alpine`, con los [digests](../scans/evidencia/2026-11-26-soft404-dinamico-r01/digests.stdout.txt) registrados. Los cuatro escenarios se bajaron con `compose down`.

## Avisos reales

| Escenario | Respuesta a una ruta ausente | Avisos en el JSON | Rutas distintas de `/` | Reglas (`id`) distintas | Avisos de cabeceras en `/` |
| --- | --- | ---: | ---: | ---: | ---: |
| `S36` · Nginx, portada con `request_id` por SSI | `200`, mismo HTML, `data-solicitud` cambia | [921](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S36/nikto.json) | 919 | 281 + 2 | 2 |
| `S37` · Nginx, misma portada con un valor fijo | `200`, mismo HTML idéntico | [2](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S37/nikto.json) | 0 | 0 + 2 | 2 |
| `S38` · Python, catch-all `200` con CSRF | `200`, plantilla, `csrf` cambia | [921](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S38/nikto.json) | 919 | 281 + 2 | 2 |
| `S39` · Python, misma plantilla con `404` | `404` | [4](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S39/nikto.json) | 2 | 2 + 2 | 2 |

- Los conjuntos `(id, url)` de `S36` y `S38` son **idénticos**. El mecanismo no depende del servidor.
- Conteo por regla en [`avisos-por-id`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S36/avisos-por-id.stdout.txt). 252 reglas de recursos aportan un aviso cada una. Las que llevan `@CGIDIRS` u otras variables aportan hasta 23 (p. ej. `006441` «AWStats redirection file.», `002888` «Default CGI found.»). Por extensión (sobre los 921): 184 `.cgi`, 177 sin extensión, 108 `.txt`, 73 `.pl`, 65 `.exe` y 29 directorios.
- Ejemplos literales de `S36`: `006530 /.git/index` «Git Index file may contain directory listing information.», `007226 /.env` «.env file found. The .env file may contain credentials.», `007224 /.gitignore`, `006205 /config/readme.txt` «Readme file found.».
- Los dos avisos de `/` (`007342` sobre X-Frame-Options y `007352` sobre X-Content-Type-Options) aparecen en los cuatro escenarios. Evalúan cabeceras, no la existencia de un recurso, y quedan fuera de esta familia. El control de cuerpos no sirve para ellos.

## Controles

Para cada aviso, [`control-soft404.py`](../scans/lib/control-soft404.py) hizo `GET` a la ruta informada, repitió el mismo `GET` y pidió una ruta aleatoria del mismo directorio y extensión. Comparó estado y SHA-256 del cuerpo, crudo y normalizado; la normalización solo reemplaza el valor del token. Los resultados están en `S3x/control-avisos.stdout.txt` y los cuerpos, en `S3x/control-cuerpos/` (los 5 primeros y todos los que difieren).

| Escenario | Rutas iguales a la ausente (normalizado) | Distintas | Cuerpo crudo distinto al repetir la misma ruta | Registro: archivo que resolvió el servidor para Nikto |
| --- | ---: | ---: | ---: | --- |
| `S36` | 919/919 | 0 | 919/919 | `index.html` en 2039 de 2046 solicitudes; 7 `400` (URI absolutas a 169.254.169.254, etc.) |
| `S38` | 917/919 | 2: `/data/readme.txt`, `/uploads/readme.txt` | 917/919 (los 2 reales son estables) | `PLANTILLA` 2007, `index.html` 42, cada `readme.txt` 1 |
| `S39` | 0/2 | 2 (`200` frente a `404`) | 0/2 | `PLANTILLA` (`404`) 1595, cada `readme.txt` 1 |

- Árbol e inventario con SHA-256: [`S36/archivos`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S36/archivos.stdout.txt) contiene solo `index.html`. [`S38/archivos`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S38/archivos.stdout.txt) contiene `index.html`, `data/readme.txt` y `uploads/readme.txt`; ningún otro recurso informado existe.
- Configuración efectiva: [`S36/nginx-config`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S36/nginx-config.stdout.txt) (`ssi on; try_files $uri /index.html;`, igual en `S37`); [`S38/app-config`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S38/app-config.stdout.txt) (`SOR2_MODO=catchall`, frente a `estricto` en `S39`, mismo SHA-256 de `app.py`).
- Controles con curl previos a Nikto: dos rutas ausentes en `S36` [difieren solo en `data-solicitud`](../scans/evidencia/2026-11-26-soft404-dinamico-r01/S36/curl-ausente-1.cuerpo); en `S37` son byte a byte iguales a la portada.

## Adjudicación propuesta

| Grupo (mecanismo × escenario) | Avisos crudos | Etiqueta propuesta | Fundamento |
| --- | ---: | --- | --- |
| `S36` · reserva con token (SSI `request_id`) | 919 | `DESCARTADO` | Mismo estado y cuerpo normalizado que una ruta ausente; el árbol solo contiene `index.html`; el registro resuelve cada ruta a `index.html`. |
| `S38` · reserva con token (CSRF) | 917 | `DESCARTADO` | Ídem con `PLANTILLA`. Incluye `006205`, `006207` y `006208` («Readme file found.»). |
| `S38` · archivo real | 2 (`006206`, `006209`) | `SUSTENTADO` | Cuerpo estable y distinto de la plantilla; archivo presente en el árbol; el registro resuelve el `readme.txt` real. |
| `S39` · archivo real | 2 (`006206`, `006209`) | `SUSTENTADO` | Ídem, con `404` real para la ruta ausente. |
| `S37` · reserva estática | 0 | Sin aviso (condición) | El filtro nativo funcionó, como en S21/S24. |
| Cabeceras en `/` (4 escenarios) | 8 | Fuera de familia; sin adjudicar | Otro mecanismo. |

El par más limpio está dentro de `S38`: la **misma regla y el mismo mensaje** (`Readme file found.`) es `SUSTENTADO` para `/data/readme.txt` y `/uploads/readme.txt`, y `DESCARTADO` para `/config/readme.txt`, `/log/readme.txt` y `/logs/readme.txt`, en el mismo servidor y la misma corrida.

## Advertencias metodológicas

- **919 avisos no son 919 casos.** Todos los descartados de un escenario tienen la misma causa (una plantilla con token) y el mismo resultado del control. Si entran como filas independientes, la clase negativa queda inflada artificialmente y un clasificador aprende «este servidor» en lugar de «este mecanismo». Propuesta: una unidad por **mecanismo × escenario** (4 unidades adjudicables arriba), con peso 1 o con una muestra pequeña y fija por unidad (p. ej. los 5 avisos de `readme.txt` más 3 o 4 reglas elegidas de antemano), particiones de validación por grupo y los avisos crudos conservados como respaldo, no como filas.
- `S36` y `S38` informan exactamente las mismas 919 rutas: son dos réplicas del mismo fenómeno en servidores distintos, no 1838 observaciones.
- La normalización del control conoce el token del laboratorio. Un B1 o M1 externo no lo conoce. La señal externa equivalente es que el cuerpo cambia entre dos `GET` idénticos y que, salvo un fragmento corto, es casi igual al de una ruta aleatoria (difflib o distancia de edición). Habría que medirla sin las variables internas.
- Para M1 hay que excluir escenario, puerto, `SOR2_MODO`, nombres de archivos internos, el campo `archivo=` del registro y la etiqueta. El conteo de avisos por host (921 frente a 4) es una pista muy fuerte, pero es una variable de contexto: si se usa, debe declararse, porque hace trivial la tanda.
- Alcance limitado a `-Tuning 2` y al plugin `tests`. No se generaliza a otras categorías, plugins ni versiones. Corrida única (`r01`), en macOS en lugar de Debian.
- `.env`, `.git/index` y similares aparecen como «encontrados» solo por el mecanismo: no existen en ningún contenedor.
