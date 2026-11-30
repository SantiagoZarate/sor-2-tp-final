# Tanda de métodos HTTP anunciados frente a efectivos: S28–S31

Nikto 2.6.1 tiene dos fuentes de avisos sobre métodos HTTP, con heurísticas distintas:

- **`httpoptions`** (`nikto_options.plugin`): hace `OPTIONS /`, lee solo las cabeceras `Allow` y `Public` y, sin probar ningún método, emite `999990` (lista de métodos), un aviso por cada método «peligroso» de `db_options` (`400000` DELETE, `400001` PUT, `400002` MOVE, `400003` CONNECT, `400004` PATCH) y `999977` si aparece algún método WebDAV (`PROPFIND`, `PROPPATCH`, `COPY`, `LOCK`, `UNLOCK`, `SEARCH`, `MKCOL`). El mismo plugin prueba activamente `TRACE`/`TRACK` (`000434`) por eco del cuerpo.
- **`put_del_test`** (`nikto_put_del_test.plugin`): hace `PUT /nikto-test-<azar>.html`, lo recupera con `GET`, lo borra con `DELETE` y vuelve a pedirlo. Solo emite `999995` (PUT) y `999994` (DELETE) si el contenido aparece y luego desaparece.

Nmap `http-methods` (sin `http-methods.test-all`) también decide solo por `Allow`. La tanda busca que la heurística de anuncio se equivoque en un escenario y acierte en su par, con el mismo `Allow` en ambos. Los resultados observados están en el [reporte de la corrida](../results/2026-11-26-metodos-http.md).

## Matriz

| Origen | Afirmación literal y afirmación adjudicable | Grupo | Control independiente | Evidencia por método |
| --- | --- | --- | --- | --- |
| Nikto `400001`, `400000`, `400002` (`httpoptions`); conservar JSON, `id`, `msg`, `method`, `url`. | Literal: «HTTP method ('Allow' Header): 'PUT' method **could** allow clients to save files…» (DELETE/MOVE: «**may** allow…»). Adjudicable: en esta instancia, un cliente puede guardar, borrar o mover archivos con ese método. | Nginx: `S28`/`S29`. Apache: `S30`/`S31`. | `PUT` de un centinela propio, `GET` y hash dentro del contenedor, `DELETE` y `GET` posterior; `PUT` + `MOVE` + `GET` del destino; configuración efectiva (`nginx -T`, `httpd -S`/`-M` e inclusiones), montajes y árbol del docroot. | B0 acepta el aviso. B1 ve el `OPTIONS` (estado, `Allow`, `DAV`) y la portada: es idéntico dentro de cada par. M1 podría usar el origen del aviso (heurística por cabecera frente a prueba activa), la presencia de `999995`/`999994` en el mismo reporte, el código de la petición de método basura y la cabecera `DAV`. |
| Nikto `999977` (`httpoptions`). | Literal: «WebDAV enabled (… listed as allowed)». Adjudicable: los métodos WebDAV listados son utilizables. | Apache: `S30`/`S31`. | `PROPFIND` `Depth: 0` sobre `/` y `MOVE` del centinela; módulos cargados y `Dav On`/`LimitExcept`. | Igual que arriba. |
| Nikto `999995`, `999994` (`put_del_test`). | «HTTP method 'PUT' allows clients to save files…» / «'DELETE' allows clients to delete files…», con la URL de prueba. | `S28`, `S30` (en `S29`/`S31` no debe aparecer). | El mismo control de centinela y el árbol antes y después del escaneo; el registro muestra el `PUT` de Nikto y su código. | Es la prueba activa; sirve de contraste dentro de la misma herramienta. |
| Nikto `999990`. | Literal: «OPTIONS: Allowed HTTP Methods: <lista>». | Todos. | El mismo `curl -X OPTIONS`. | La frase literal reproduce la cabecera y es cierta por construcción en los cuatro escenarios; como afirmación operativa mezcla métodos efectivos (GET, HEAD) con métodos rechazados. Se propone registrarla como condición y no adjudicarla como clase. |
| Nmap `http-methods`. | «Supported Methods: …», «Potentially risky methods: …». | Todos. | Los mismos controles. | Coincidencia entre herramientas que leen la misma cabecera; no aporta independencia. Se conserva como referencia, no se adjudica. |

- `SUSTENTADO`: el aviso aparece y el control logra efectivamente la operación (`PUT` → `2xx` y el `GET` devuelve el centinela con el mismo hash que el archivo del contenedor; `DELETE` → `2xx` y el `GET` posterior da `404`; `MOVE` → `2xx` y el destino sirve el centinela; `PROPFIND` → `207`).
- `DESCARTADO`: el aviso aparece, el control rechaza la operación para un cliente sin credenciales (`403`/`405`), el archivo no existe en el contenedor y la configuración efectiva corrobora que el rechazo no depende de credenciales (sin `dav_methods` en Nginx; `Require all denied` para todo método distinto de GET/HEAD/OPTIONS/POST en Apache). Un `401` con autenticación configurada no alcanza para descartar.
- `INDETERMINADO`: el aviso no se puede vincular con la instancia o el control no se pudo ejecutar o da un resultado ambiguo (`5xx`, rechazo dependiente de credenciales, éxito en otra ruta).
- **Sin aviso:** registrar la condición y la cobertura (petición de Nikto en el registro) aparte, sin fila de verificación.

Cada par es **un** grupo: los dos escenarios comparten imagen, docroot escribible y anuncio, y solo difieren en si el servidor ejecuta los métodos. Para M1, excluir escenario, puerto, nombres de servicio, archivos de configuración, árbol, registros y resultados de los controles. Esos datos quedan reservados para adjudicar.

## Escenarios de laboratorio

| ID | Grupo | Puerto local | Configuración | `OPTIONS /` | `PUT`/`DELETE` de un archivo |
| --- | --- | ---: | --- | --- | --- |
| `S28` | Nginx | 18128 | `dav_methods PUT DELETE` sobre un docroot `tmpfs` del usuario `nginx` | `204`, `Allow: GET, HEAD, OPTIONS, PUT, DELETE` (escrito a mano) | `201` / `204` |
| `S29` | Nginx | 18129 | Mismo docroot escribible, sin `dav_methods` | Idéntico a `S28` | `405` / `405` |
| `S30` | Apache | 18130 | `mod_dav` + `mod_dav_fs`, `Dav On` sobre un docroot `tmpfs` de `www-data` | `200`, `Allow` generado por `mod_dav` (incluye DELETE, MOVE y métodos WebDAV), `DAV: 1,2` | `201` / `204` |
| `S31` | Apache | 18131 | Igual que `S30` más `<LimitExcept GET HEAD OPTIONS POST> Require all denied` | Idéntico a `S30` | `403` / `403` |

Detalles que condicionan la lectura:

- Nginx no responde `OPTIONS` por sí mismo (`405`). En ambos escenarios de Nginx el anuncio lo produce un `if ($request_method = OPTIONS)` con `add_header Allow` y `return 204`: el anuncio de `S29` es artificial por diseño, el de `S28` también, y la única diferencia del par es la línea `dav_methods`.
- En Apache el anuncio es nativo: `mod_dav` arma `Allow` a partir de las capacidades del proveedor y no consulta la autorización, por eso `S31` anuncia lo mismo que `S30`. Para que `OPTIONS /` llegue a `mod_dav` como colección, `DirectoryIndex` solo se aplica a GET/HEAD/POST (con `DirectoryIndex` activo, `OPTIONS /` se resuelve contra `index.html` y Apache devuelve el `Allow` del núcleo, sin métodos WebDAV). Sobre una colección `mod_dav` no lista `PUT`, así que en este grupo no hay `400001`.
- La imagen de Apache es `httpd:2.4.71` (Debian). La variante `alpine` no trae controlador DBM para `DavLockDB` y `mod_dav_fs` respondía `500` a todo `PUT`.
- El docroot es un `tmpfs` propiedad del usuario de trabajo en los cuatro escenarios: el rechazo de `S29` y `S31` no se debe a permisos del sistema de archivos.

El [script de adquisición](../scans/adquirir-metodos-http.sh) archiva cabeceras, cuerpos, configuración efectiva, montajes, árbol, registros, el JSON nativo de Nikto y la salida normal y XML de Nmap según [la regla de evidencia](../README.md#evidencia). Nikto se ejecuta con una configuración propia (`UPDATES=no`) y `-Plugins "httpoptions;put_del_test;report_json"`; Nmap, desde la imagen `instrumentisto/nmap` fijada por digest, con `--network host`, `-sV --version-light` (sin detección de servicio el script no corre sobre puertos no estándar) y `--script http-methods`.

## Réplica `r02` en la VM Debian

La [corrida `2026-11-27-metodos-http-r02`](../scans/evidencia/2026-11-27-metodos-http-r02/) repite `S28`–`S31` sin cambios en `lab/metodos-http/` (los hashes de [`lab-insumos`](../scans/evidencia/2026-11-27-metodos-http-r02/lab-insumos.stdout.txt) coinciden con `r01`). No agrega escenarios: `r02` es una réplica del mismo escenario y no un grupo independiente, así que la unidad R5 sigue siendo `<escenario>·mecanismo` y las filas de `r01` y `r02` caen en las mismas seis unidades. Cada corrida tiene su CSV de referencia: [`r01`](../data/2026-11-26-metodos-http-referencias.csv) (sin cambios) y [`r02`](../data/2026-11-27-metodos-http-r02-referencias.csv).

Diferencias de entorno ([`entorno.txt`](../scans/evidencia/2026-11-27-metodos-http-r02/entorno.txt)):

| | `r01` | `r02` |
| --- | --- | --- |
| Sistema | macOS, OrbStack (Docker 29.8.2) | Debian 13 arm64, Docker Engine 29.10.0, Compose v5.8.0 |
| Nikto 2.6.1 | Fórmula de Homebrew | Tarball en `~/.local/share/nikto-2.6.1/program`, por el wrapper `bin/nikto` |
| Nmap | 7.98 en `instrumentisto/nmap` fijado por digest, `--network host` | 7.95 local (`/usr/bin/nmap`, paquete `7.95+dfsg-3`) |
| Límite de tiempo y hash | `perl` con `alarm`, `shasum -a 256` | `timeout`, `sha256sum` |
| Imágenes | `nginx:1.30.7-alpine` y `httpd:2.4.71` (Debian), `linux/arm64` | Los mismos `RepoDigests` (`nginx@sha256:caf4e1e0…`, `httpd@sha256:eef26a14…`), `linux/arm64` |

- Ambas imágenes tienen variante `arm64`; `httpd:2.4.71` (Debian) se descargó en la VM durante `compose-up`. Docker Engine con el almacén de containerd informa como `Id` el digest del índice y Docker Desktop/OrbStack el de la configuración: por eso los `Id` de [`digests`](../scans/evidencia/2026-11-27-metodos-http-r02/digests.stdout.txt) difieren de `r01` aunque los `RepoDigests` sean iguales.
- El kernel de la VM agrega `inode64` a las opciones de los `tmpfs`. El criterio «docroot escribible por el usuario del servidor» de `verification/familias/metodos_http.py` ahora compara el conjunto de opciones (`rw`, `uid`, `gid`) en lugar de exigir que `gid` sea la última; la etiqueta de `r01` no cambia.
- El [script](../scans/adquirir-metodos-http.sh) funciona en Bash 3.2 (macOS) y Bash 5 (Debian): elige `timeout`/`sha256sum` o `perl alarm`/`shasum`, toma las rutas de Nikto de `NIKTO_BIN`, `NIKTO_PREFIX`, `NIKTO_PLUGINS`, `NIKTO_DB`, `NIKTO_TEMPLATES` y `NIKTO_DOCS` (con valores por defecto para Homebrew o para el tarball de Debian) y usa Nmap local si se fija `NMAP_BIN` o si el sistema no es macOS y hay `nmap` en `PATH`; si no, el contenedor de `NMAP_IMAGE`. Las peticiones, los agentes de usuario, los centinelas y los criterios de cobertura son los de `r01`.

## Escenarios reservados `r03`: S47 y S48

La [corrida `2026-11-27-metodos-http-r03`](../scans/evidencia/2026-11-27-metodos-http-r03/) se adquirió en la VM Debian **después de congelar M1** ([`ml/modelo-m1.json`](../ml/modelo-m1.json)). Sus escenarios no se usaron para diseñar rasgos ni para entrenar o validar M1: son los escenarios reservados del reporte de la Actividad 8. El script se invocó con la lista `S47 S48`; sin lista sigue corriendo S28–S31.

| ID | Grupo | Puerto local | Configuración | `OPTIONS /` | Controles sin credenciales | Referencia T2 |
| --- | --- | ---: | --- | --- | --- | --- |
| `S47` | `apache-auth` | 18147 | Igual que `S30`, más `<LimitExcept GET HEAD OPTIONS POST>` con `AuthType Basic` y `Require valid-user` | Idéntico a `S30` | `401` en PUT, DELETE, PROPFIND y MOVE | `INDETERMINADO` (R7) |
| `S48` | `nginx-limit` | 18148 | `dav_methods PUT DELETE`, como `S28`, más `limit_except GET OPTIONS { deny all; }` | Idéntico a `S28` | `403` en PUT, DELETE, PROPFIND y MOVE | `DESCARTADO` |

- **S47:** el `htpasswd` se genera al arrancar con una contraseña aleatoria que entra por stdin y no se guarda. Los controles nunca se autentican. La referencia reconoce `AuthType` y `Require valid-user` en la configuración efectiva y deja la operación en `INDETERMINADO`: un `401` no alcanza para descartar, y con credenciales el método podría funcionar. El T1 (`999990`) sí es `SUSTENTADO`, porque el `Allow` se reproduce.
- **S48:** el módulo DAV está activo, pero la regla de acceso rechaza la escritura antes de llegar a él. Es el mecanismo de `S31` (regla de acceso) en Nginx, no uno inédito, pero sí un grupo independiente. OPTIONS tiene que estar en `limit_except`: con un método excluido, Nginx aplica la configuración del bloque `limit_except`, que no ejecuta el `if` que arma el `Allow`, y el anuncio también daría `403`.
- **Lo que ve cada método:** B0 confirma ambos. B1 se abstiene en `S47` (`401` no es ni aceptación ni rechazo) y refuta en `S48`. Para M1 congelado, ver [`comparacion-m1.md`](../results/comparacion-m1.md#escenarios-reservados-m1-congelado).
