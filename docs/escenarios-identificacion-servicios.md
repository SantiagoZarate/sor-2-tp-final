# Tanda de identificación de servicio, producto y versión: S40–S44

Las 23 afirmaciones adjudicadas hasta ahora son `SUSTENTADO`. Esta tanda busca casos en que la **heurística de identificación** del escáner se equivoque, y los pone junto a un caso de la misma base en que acierte. Solo cuentan afirmaciones **literales** del XML de Nmap o del JSON nativo de Nikto, no las inferencias del análisis. Por la misma razón se descartaron antes las «atribuciones al frontal» de `S12`/`S13`. La tabla muestra lo **esperado**; lo observado está en el [reporte de la corrida](../results/2026-11-26-identificacion-servicios.md).

Se estudian dos mecanismos:

- **(a) Nombre por tabla de puertos.** Si Nmap no consulta el servicio, o lo consulta y no reconoce ninguna respuesta, informa `<service name="…" method="table" conf="3"/>`. El nombre sale de `nmap-services` según el número de puerto (`3306/tcp` → `mysql`). Con `-sV`, la salida normal agrega `?` (`mysql?`), pero el XML no tiene ese signo: la incertidumbre queda solo en `method` y `conf`.
- **(b) Banner falsificado.** Las firmas `http` de Nmap y el plugin `outdated` de Nikto leen la cabecera `Server`. Un servidor que no es Apache puede anunciar `Apache/2.4.49 (Unix)`.

## Escenarios

Todo se publica solo en `127.0.0.1` del host. Nmap no está instalado en el Mac: corre en el contenedor `instrumentisto/nmap`, fijado por digest en cada corrida, y escanea desde la red por defecto del proyecto Compose usando el nombre de servicio y el **puerto interno**. Así `3306` sigue siendo el puerto que ve Nmap; un puerto publicado como `18143` no tiene nombre en la tabla.

| ID | Grupo (base compartida) | Puerto interno · host | Servicio real | Resultado esperado del control |
| --- | --- | --- | --- | --- |
| `S40` | **Banner Apache 2.4.49** (misma página `It works!`) | `80` · `127.0.0.1:18140` | Imagen oficial `httpd:2.4.49` con configuración por defecto | `httpd -v` = `Apache/2.4.49`; el proceso `httpd` escucha en `:80`. |
| `S41` | Banner Apache 2.4.49 | `80` · `127.0.0.1:18141` | `http.server` de Python 3.13 con `version_string()` = `Apache/2.4.49 (Unix)` ([código](../lab/identificacion-servicios/python/banner_apache.py)) | No hay `httpd` en el contenedor; escucha `python3`. |
| `S42` | **Python en el puerto 3306** (misma imagen) | `3306` · `127.0.0.1:18142` | `python3 -m http.server 3306` | Responde HTTP; no envía saludo MySQL. |
| `S43` | Python en el puerto 3306 | `3306` · `127.0.0.1:18143` | [Servicio mudo](../lab/identificacion-servicios/python/mudo.py): acepta TCP y nunca responde | Sin saludo ni respuesta a `GET`; escucha `python3`. |
| `S44` | **Control MariaDB en 3306** | `3306` · `127.0.0.1:18144` | `mariadb:11.4` | Saludo MySQL con versión; `mariadbd --version`. |

`S44` está fuera de los pares porque tiene una base distinta. Sirve de caso en que el nombre por tabla **acierta**, para que `method="table"` no se convierta por sí solo en un atajo hacia `DESCARTADO`.

## Matriz de afirmaciones

| Escáner y mecanismo | Afirmación literal y campo exacto | Escenarios | Control independiente (adjudicación) | Visible para B1 y M1 desde afuera |
| --- | --- | --- | --- | --- |
| Nmap, sin `-sV` | `nmaprun/host/ports/port/service/@name` con `@method="table"`, `@conf="3"` | `S40`–`S44` (`nmap-tabla.xml`) | Proceso que tiene el socket en escucha (`/proc`), binario y versión; sonda de protocolo | `method`, `conf`, si el nombre coincide con la sonda de protocolo |
| Nmap, `-sV --version-light` | `service/@name`, con su `@method` y `@conf` | `S40`–`S44` (`nmap-sV.xml`) | Igual | Igual |
| Nmap, `-sV` | `service/@product` | `S40`–`S42`, `S44` si se informa | Binario que escucha el puerto y su versión (`httpd -v`, `python3`, `mariadbd --version`) | Coincidencia Nmap-Nikto, cabeceras y saludo |
| Nmap, `-sV` | `service/@version` (y `@extrainfo`, aparte) | Igual | Igual | Igual |
| Nikto `outdated` (`600050`) | `vulnerabilities[].msg` = `Apache/2.4.49 appears to be outdated (current is at least 2.4.68).` | `S40`, `S41` | Igual, más la entrada de `db_outdated` guardada en la raíz de la corrida | Banner, coincidencia con Nmap y diferencias de forma de la respuesta HTTP |

**Criterios.** Se adjudican por separado `name`, `product` y `version`:

- `SUSTENTADO`: el inventario reservado identifica el proceso que escucha en ese puerto y su binario o protocolo coincide con lo afirmado. Para `version`, la versión instalada del **mismo producto** coincide.
- `DESCARTADO`: el proceso que escucha es otro, el binario afirmado no existe en el contenedor y la sonda de protocolo es compatible con el inventario y no con la afirmación. La `version` de un producto ausente se descarta, pero **depende** del descarte del producto. Hay que contarla como afirmación ligada, no como un caso independiente.
- `INDETERMINADO`: no se puede vincular el puerto con un proceso o el inventario no alcanza para distinguir. Un timeout no prueba ausencia.
- Un atributo **omitido** no es una afirmación. Por ejemplo, si `S43` no trae `product`, se registra como identificación incompleta en la tabla de condiciones.
- En Nikto `600050`, la parte adjudicable es la identificación `Apache/2.4.49`. La frase «current is at least 2.4.68» compara con la base `db_outdated` de Nikto. No se verifica de forma independiente cuál es la última versión publicada.

**Qué ve cada método.** B0 acepta todo aviso. B1 puede usar comprobaciones externas, como cabeceras HTTP, el saludo TCP y la respuesta a un `GET`. M1 puede usar `method`, `conf`, que haya o no `product`/`version`, la coincidencia entre Nmap y Nikto y señales de la sonda externa, como la versión HTTP de la respuesta o la presencia de `ETag`/`Accept-Ranges`. Las variables se reservan para la adjudicación: ejecutable y versión dentro del contenedor, procesos y sockets en `/proc`, configuración e imágenes. Se excluyen el ID de escenario, el puerto asignado, el nombre del servicio de Compose y la etiqueta. La sonda externa también se usa para adjudicar: hay que declarar ese control compartido al interpretar el acuerdo de B1 o M1 con la referencia.

## Adquisición

```bash
bash scans/adquirir-identificacion-servicios.sh . scans/evidencia/<corrida-nueva>
```

El [script](../scans/adquirir-identificacion-servicios.sh) es compatible con Bash 3.2 de macOS y exige un directorio nuevo. Levanta el [proyecto Compose](../lab/identificacion-servicios/compose.yaml) con un nombre de proyecto propio de la corrida y fija la imagen de Nmap por digest. En la raíz guarda versiones, digests, la red, `nmap-services` para `80` y `3306` y los SHA-256 de los insumos de Nikto, incluidas las reglas de `db_outdated`. Por escenario guarda:

- `nmap-tabla`: `nmap -n -Pn -sT --host-timeout 120s -p <puerto-interno> -oX nmap-tabla.xml <servicio>`.
- `nmap-sV`: `nmap -n -Pn -sT -sV --version-light --host-timeout 600s -p <puerto-interno> -oX nmap-sV.xml <servicio>`.
- `nikto` (solo `S40`, `S41`): `nikto -h http://127.0.0.1:<puerto>/ -Plugins 'outdated;report_json' -nointeractive -nolookup -nossl -nocheck -useragent SOR2-Nikto-identificacion -timeout 5 -maxtime 120s -Format json -output nikto.json`.
- Controles: `inventario` ([`/proc`](../lab/identificacion-servicios/inventario.sh), porque las imágenes no traen `ps` ni `ss`), `binarios`, `version`, `curl` (HTTP) y `saludo` ([sonda TCP](../scans/sonda-saludo.py)). En `S43` se agrega además `saludo-http`.

No se captura el registro de MariaDB, porque contiene la contraseña aleatoria de root. Al final se bajan solo los contenedores del proyecto; las imágenes se conservan.

## r02 en Debian y escenario S46

La [corrida r02](../results/2026-11-27-identificacion-servicios-r02.md) repite S40–S44 en la VM Debian, con Nmap 7.95 local apuntando a la IP del contenedor en la red de Compose. Además agrega `S46` (`127.0.0.1:18146`, puerto interno `80`, grupo **Banner Apache 2.4.49**): OpenResty con `server_tokens off` y `more_set_headers "Server: Apache/2.4.49 (Unix)"` ([configuración](../lab/identificacion-servicios/openresty/nginx.conf)). Responde HTTP/1.1 con `ETag`, `Accept-Ranges`, `Last-Modified` y `Content-Length`, y sirve la misma página que `S40`. Es el banner falso que no se puede distinguir por la forma de la respuesta. Control: el proceso que escucha es `openresty` y no hay binario `httpd`.
