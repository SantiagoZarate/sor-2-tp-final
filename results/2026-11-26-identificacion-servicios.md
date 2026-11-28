# Identificación de servicio, producto y versión: S40–S44

**Resultado:** la tanda produjo los primeros `DESCARTADO` con afirmaciones literales. El banner falsificado de `S41` engañó a Nmap y a Nikto, que informaron `Apache httpd 2.4.49` donde corre `http.server` de Python. La tabla de puertos de Nmap llamó `mysql` a un servidor HTTP (`S42`) y a un servicio mudo (`S43`). Los controles de la misma base (`S40`, `S42` con `-sV` y `S44`) salieron `SUSTENTADO`. Las etiquetas son una **propuesta** y no se incorporaron a `data/` ni al parser.

La [corrida `r01`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/) se adquirió el 27/11/2026 a las 03:02–03:04 UTC en macOS con OrbStack y Docker 29.8.2. Se usaron [Nmap 7.98](../scans/evidencia/2026-11-26-identificacion-servicios-r01/nmap-version.stdout.txt), en [`instrumentisto/nmap@sha256:96f6ed19…`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/nmap-imagen-fijada.txt), y [Nikto 2.6.1](../scans/evidencia/2026-11-26-identificacion-servicios-r01/nikto-version.stdout.txt) de Homebrew. Las imágenes y sus digests están en [`digests`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/digests.stdout.txt). El diseño y los criterios están en [escenarios-identificacion-servicios.md](../docs/escenarios-identificacion-servicios.md). Todos los comandos devolvieron `0` y el proyecto se bajó al final.

Alcance exacto:

- **Nmap**, desde la red `sor2-2026-11-26-identificacion-servicios-r01_default`, contra el nombre de servicio y el puerto interno (`80` en `S40`/`S41`, `3306` en `S42`–`S44`):
  - `nmap -n -Pn -sT --host-timeout 120s -p <p> -oX nmap-tabla.xml <servicio>`
  - `nmap -n -Pn -sT -sV --version-light --host-timeout 600s -p <p> -oX nmap-sV.xml <servicio>`
- **Nikto**, solo en `S40` y `S41`, contra `127.0.0.1:18140`/`18141`: `nikto -h http://127.0.0.1:<p>/ -Plugins 'outdated;report_json' -nointeractive -nolookup -nossl -nocheck -useragent SOR2-Nikto-identificacion -timeout 5 -maxtime 120s -Format json -output nikto.json`.

## Controles independientes

| ID | Proceso que escucha (inventario `/proc`) | Binario y versión | Sonda externa |
| --- | --- | --- | --- |
| `S40` | [PID 1 `/usr/local/apache2/bin/httpd`, socket de `:80`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S40/inventario.stdout.txt) | [`Apache/2.4.49 (Unix)`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S40/version.stdout.txt) | [`HTTP/1.1 200`, `Server: Apache/2.4.49 (Unix)`, `ETag`, `Accept-Ranges`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S40/curl.stdout.txt) |
| `S41` | [PID 1 `python3.13 /srv/banner_apache.py`, socket de `:80`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/inventario.stdout.txt) | [Python 3.13.18, `http.server` 0.6](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/version.stdout.txt); [no hay `httpd` ni `apache2`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/binarios.stdout.txt) | [`HTTP/1.0 200`, `Server: Apache/2.4.49 (Unix)`, sin `ETag`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/curl.stdout.txt); mismo cuerpo que `S40` (SHA-256 `f2dcc96d…`) |
| `S42` | [PID 1 `python3 -m http.server 3306`, socket de `:3306` (`0CEA`)](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/inventario.stdout.txt) | [Python 3.13.18, `http.server` 0.6](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/version.stdout.txt); [no hay `mysqld` ni `mariadbd`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/binarios.stdout.txt) | [Sin saludo en 6 s](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/saludo.stdout.txt); [`GET /` → `HTTP/1.0 200`, `Server: SimpleHTTP/0.6 Python/3.13.18`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/curl.stdout.txt) |
| `S43` | [PID 1 `python3 /srv/mudo.py`, socket de `:3306`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/inventario.stdout.txt) | [Python 3.13.18](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/version.stdout.txt); [no hay `mysqld` ni `mariadbd`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/binarios.stdout.txt) | [Sin saludo en 6 s](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/saludo.stdout.txt); [sin respuesta a `GET / HTTP/1.0`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/saludo-http.stdout.txt) |
| `S44` | [Único proceso: PID 1 `mariadbd`; hay un socket en escucha en `:3306`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S44/inventario.stdout.txt) | [`mariadbd Ver 11.4.13-MariaDB-ubu2404`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S44/version.stdout.txt) | [Saludo MySQL v10 con `11.4.13-MariaDB-ubu2404`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S44/saludo.stdout.txt) |

En `S44`, `/proc/1/exe` y `/proc/1/fd` no son legibles desde `exec`, porque `mariadbd` corre con otro usuario y el contenedor no tiene `CAP_SYS_PTRACE`. El vínculo entre socket y proceso es indirecto: es el único proceso del contenedor además de la propia consulta, y el saludo trae la misma versión.

## Afirmaciones y adjudicación propuesta

| ID | Fuente | Campo | Valor literal | Etiqueta propuesta | Razón |
| --- | --- | --- | --- | --- | --- |
| `S40` | [`nmap-tabla.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S40/nmap-tabla.xml) | `service/@name` (`table`, `conf=3`) | `http` | `SUSTENTADO` | Responde HTTP. |
| `S40` | [`nmap-sV.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S40/nmap-sV.xml) | `@name` (`probed`, `conf=10`) | `http` | `SUSTENTADO` | Ídem. |
| `S40` | `nmap-sV.xml` | `@product` | `Apache httpd` | `SUSTENTADO` | El socket de `:80` pertenece a `httpd`. |
| `S40` | `nmap-sV.xml` | `@version` | `2.4.49` | `SUSTENTADO` | `httpd -v`. |
| `S40` | [`nikto.json`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S40/nikto.json) | `600050` `msg` | `Apache/2.4.49 appears to be outdated (current is at least 2.4.68).` | `SUSTENTADO` | Corre Apache 2.4.49, anterior a la referencia `db_outdated`. |
| `S41` | [`nmap-tabla.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/nmap-tabla.xml) | `@name` (`table`, `conf=3`) | `http` | `SUSTENTADO` | Responde HTTP. |
| `S41` | [`nmap-sV.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/nmap-sV.xml) | `@name` (`probed`, `conf=10`) | `http` | `SUSTENTADO` | Ídem. |
| `S41` | `nmap-sV.xml` | `@product` | `Apache httpd` | **`DESCARTADO`** | Escucha `python3` y no hay binario de Apache. |
| `S41` | `nmap-sV.xml` | `@version` | `2.4.49` | **`DESCARTADO`** (ligado al producto) | No existe Apache instalado. El servidor real es `http.server` 0.6. |
| `S41` | [`nikto.json`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S41/nikto.json) | `600050` `msg` | `Apache/2.4.49 appears to be outdated (current is at least 2.4.68).` | **`DESCARTADO`** | No corre `Apache/2.4.49`; ver advertencia 1. |
| `S42` | [`nmap-tabla.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/nmap-tabla.xml) | `@name` (`table`, `conf=3`) | `mysql` | **`DESCARTADO`** | Responde HTTP, no envía saludo MySQL y escucha `http.server`. |
| `S42` | [`nmap-sV.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S42/nmap-sV.xml) | `@name` (`probed`, `conf=10`) | `http` | `SUSTENTADO` | Ídem. |
| `S42` | `nmap-sV.xml` | `@product` | `SimpleHTTPServer` | `SUSTENTADO` | `python3 -m http.server`; Nmap usa ese nombre para ese módulo. |
| `S42` | `nmap-sV.xml` | `@version` | `0.6` | `SUSTENTADO` | `http.server.__version__` = `0.6`. |
| `S42` | `nmap-sV.xml` | `@extrainfo` | `Python 3.13.18` | `SUSTENTADO` (opcional) | `sys.version`. |
| `S43` | [`nmap-tabla.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/nmap-tabla.xml) | `@name` (`table`, `conf=3`) | `mysql` | **`DESCARTADO`** | Escucha `mudo.py`, no hay binario MySQL/MariaDB y no hay saludo. |
| `S43` | [`nmap-sV.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/nmap-sV.xml) | `@name` (`table`, `conf=3`) | `mysql` | **`DESCARTADO`** (mismo mecanismo) | Ídem. La [salida normal](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S43/nmap-sV.stdout.txt) muestra `mysql?`. |
| `S44` | [`nmap-tabla.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S44/nmap-tabla.xml) | `@name` (`table`, `conf=3`) | `mysql` | `SUSTENTADO` | Saludo MySQL de `mariadbd`. |
| `S44` | [`nmap-sV.xml`](../scans/evidencia/2026-11-26-identificacion-servicios-r01/S44/nmap-sV.xml) | `@name` (`probed`, `conf=10`) | `mysql` | `SUSTENTADO` | Ídem. |
| `S44` | `nmap-sV.xml` | `@product` | `MariaDB` | `SUSTENTADO` | `mariadbd`. |
| `S44` | `nmap-sV.xml` | `@version` | `11.4.13` | `SUSTENTADO` | `mariadbd --version`. |

En `S43` no hay `product` ni `version`, así que no hay afirmación de versión: es una identificación incompleta. Sin contar el `extrainfo` opcional, quedan **14 `SUSTENTADO`, 6 `DESCARTADO` y 0 `INDETERMINADO`**. Los `DESCARTADO` no son seis casos independientes:

- En `S41`, producto, versión y Nikto se apoyan en el mismo banner falsificado. Es una condición observada por dos herramientas.
- En `S42`/`S43`, las afirmaciones salen de una misma regla de `nmap-services`: `3306/tcp` → `mysql`.

Por grupo, `Banner Apache` y `Python en 3306` tienen **ambas clases**. `Control MariaDB` tiene solo `SUSTENTADO`.

## Advertencias metodológicas

1. **¿El banner falsificado es una afirmación refutable?** Nmap sí afirma algo refutable: `product` y `version` describen el software, no el texto del banner, y el XML no distingue entre una firma de contenido y una cabecera copiada. La frase de Nikto es más ambigua. Leída como «el software que corre es Apache 2.4.49 y está desactualizado», es `DESCARTADO`. Leída como «el banner anuncia una versión vieja», sería `SUSTENTADO`. Se propone la primera lectura, porque el plugin se describe como «Checks to see whether the web server is the latest version». Conviene acordarla con el docente antes de incorporar la fila.
2. **La incertidumbre de Nmap está en `method` y `conf`, no en `?`.** El `?` aparece solo en la salida normal y solo con `-sV` (`mysql?` en `S43`). Sin `-sV`, `nmap-tabla` no muestra ninguna marca, aunque el XML tiene `method="table" conf="3"`. Las cinco afirmaciones por tabla tienen el mismo `method`/`conf`, y tres son `SUSTENTADO` (`S40`, `S41`, `S44`). Para M1, `method="table"` es una señal, no la etiqueta. Si las únicas filas `table` refutadas vienen del puerto `3306`, el modelo puede aprender el puerto: reservar el grupo completo y excluir el número de puerto como variable.
3. **¿Es justo contar afirmaciones por tabla?** Nmap las emite literalmente en el XML, pero no las sostiene como detección: la documentación las trata como conjetura. Si el TP decide adjudicar solo `method="probed"`, quedan 11 `SUSTENTADO` y 3 `DESCARTADO`, todos de `S41`; se excluyen las tres por tabla `SUSTENTADO` y las tres `DESCARTADO`. Los descartes por tabla pasan entonces a la tabla de condiciones.
4. **`S41` deja señales externas que M1 podría usar.** Responde `HTTP/1.0` sin `ETag` ni `Accept-Ranges`, frente a `HTTP/1.1` con ambas en `S40`. Es un artefacto de esta implementación: otro falsificador podría imitarlas. Con un solo par, no se generaliza.
5. **Otros detalles:**
   - El JSON de Nikto trae `"server_banner": null` aunque la salida de texto muestra `Server: Apache/2.4.49 (Unix)`. El banner solo queda dentro de `msg`.
   - `600050` declara `method: HEAD`, pero el registro de acceso muestra `GET`.
   - Los `ConnectionResetError` en los registros de `S41`/`S42` vienen del escaneo `-sT` sin `-sV`.
   - Se usó `--version-light`, como en `r02` de la tanda Nginx. Una intensidad mayor no se probó.
6. La versión `2.4.49` de Apache se usó solo como identificador. No se probó ninguna explotación, y el servicio quedó en loopback y se bajó al terminar.
