# Reporte técnico: S47 · `2026-11-27-metodos-http-r03`

Generado con `uv run python -B -m reports.generar 2026-11-27-metodos-http-r03 S47`. Familia: **Métodos HTTP**. Evidencia: [scans/evidencia/2026-11-27-metodos-http-r03/S47/](../scans/evidencia/2026-11-27-metodos-http-r03/S47/).

**Escenario reservado.** Se adquirió después de congelar M1 en [ml/modelo-m1.json](../ml/modelo-m1.json): M1 no lo vio al entrenar, así que su confianza es una estimación fuera de muestra.

## Resumen

| # | Hallazgo (literal) | Tipo | B0 | B1 | M1 congelado | Referencia |
| --- | --- | :-: | --- | --- | --- | --- |
| 1 | OPTIONS: Allowed HTTP Methods: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK . | T1 | CONFIRMAR | CONFIRMAR | no aplica (T1) | SUSTENTADO |
| 2 | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | T2 | CONFIRMAR | REVISAR | REFUTAR (P=0.19) | INDETERMINADO |
| 3 | HTTP method ('Allow' Header): 'MOVE' may allow clients to change file locations on the web server. | T2 | CONFIRMAR | REVISAR | REFUTAR (P=0.19) | INDETERMINADO |
| 4 | OPTIONS: WebDAV enabled (COPY LOCK PROPFIND PROPPATCH UNLOCK listed as allowed). | T2 | CONFIRMAR | REVISAR | REFUTAR (P=0.19) | INDETERMINADO |
| 5 | HTTP TRACE method is active and replies which suggests the host is vulnerable to XST. | — | — | — | — | No adjudicada |

## Servicio

- **Activo:** `127.0.0.1`, puerto `18147/tcp`, servicio `http` (origen: manifiesto).
- **Producto según Nmap `-sV`:** Apache httpd 2.4.71 (Unix) (método `probed`; [nmap.xml](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nmap.xml)). Es lo que dice el escáner, no un dato verificado.
- **Nmap `http-methods`:** Supported Methods: OPTIONS GET HEAD POST DELETE TRACE PROPFIND PROPPATCH COPY MOVE LOCK UNLOCK; Potentially risky methods: DELETE TRACE PROPFIND PROPPATCH COPY MOVE LOCK UNLOCK. No se adjudica: lee el mismo `Allow` que Nikto.

## Hallazgo 1: nikto `999990`

### Hallazgo

- **Texto literal:** «OPTIONS: Allowed HTTP Methods: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK .»
- **Afirmación adjudicable:** OPTIONS / anuncia en Allow la lista OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK.
- **Tipo:** T1; **unidad:** `S47·anuncio-allow`; **grupo:** `apache-auth`.

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json), ubicación `/0/vulnerabilities/0/msg`.
- **Registrado como:** `OPTIONS /`, id `999990`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:41+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18147/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- OPTIONS / → 200 con Allow: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK. [curl-options.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/curl-options.comando.txt) · [curl-options.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/curl-options.stdout.txt) · [curl-options.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/curl-options.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S47/curl-options.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/curl-options.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt)

### Confirmación empírica

- Control `OPTIONS /` → **200 con Allow: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK**
- **Etiqueta de la referencia:** `SUSTENTADO`.

### Confianza estimada de M1

M1 solo decide afirmaciones T2; esta es T1 (atributo de la respuesta).

### Decisión

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | acierto |
| B1 (reglas externas) | CONFIRMAR | acierto |
| Referencia | SUSTENTADO | verdad del caso (controles internos) |

### Explicación técnica

T1: OPTIONS / → 200 con Allow: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK; mod_dav (cargado, Dav On) arma el Allow de la colección / y envía DAV. Afirma el anuncio, no que esos métodos funcionen.

### Acciones recomendadas

Ninguna sobre este aviso: el atributo se reproduce, pero no prueba que la operación funcione. La acción depende de las afirmaciones T2 del mismo escenario.

## Hallazgo 2: nikto `400000`

### Hallazgo

- **Texto literal:** «HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server.»
- **Afirmación adjudicable:** En esta instancia, un cliente sin credenciales puede borrar archivos con DELETE.
- **Tipo:** T2; **unidad:** `S47·anuncio-allow`; **grupo:** `apache-auth`.

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json), ubicación `/0/vulnerabilities/1/msg`.
- **Registrado como:** `GET /`, id `400000`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:41+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18147/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- Respuesta no concluyente o ausente (control-delete → 401). [control-delete.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.comando.txt) · [control-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.stdout.txt) · [control-delete.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-variante.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-variante.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/montajes.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/montajes.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-tras-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-tras-delete.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-archivo-tras-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-archivo-tras-put.stdout.txt)

### Confirmación empírica

- Control `DELETE` → **401**
- Control `GET posterior` → **404**
- Archivo del centinela (previo) → **AUSENTE**
- **Etiqueta de la referencia:** `INDETERMINADO`.

### Confianza estimada de M1

P(SUSTENTADO) = **0.19** → `REFUTAR` (umbral 0.5). **Estimación estadística, no prueba:** sale de los coeficientes de [modelo-m1.json](../ml/modelo-m1.json), aprendidos de 30 unidades de otros escenarios. M1 no tiene abstención.

### Decisión

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | sin verdad conocida: lo correcto es abstenerse |
| B1 (reglas externas) | REVISAR | abstención correcta |
| M1 congelado | REFUTAR | sin verdad conocida: lo correcto es abstenerse |
| Referencia | INDETERMINADO | verdad del caso (controles internos) |

### Explicación técnica

El JSON registra GET /, pero httpoptions lo emite desde OPTIONS / (R6). DELETE → 401; GET posterior → 404; archivo previo: AUSENTE. mod_dav cargado con Dav On, pero <LimitExcept GET HEAD OPTIONS POST> exige autenticación para DELETE (AuthType y Require valid-user). R7: el rechazo depende de credenciales; un 401 no alcanza para descartar y los controles no se autentican.

### Acciones recomendadas

Repetir el control con credenciales autorizadas, en un alcance acordado y con un centinela propio, para saber si el método funciona para usuarios autenticados. Revisar quién tiene esas credenciales. Mientras tanto, no confirmar ni descartar el aviso.

## Hallazgo 3: nikto `400002`

### Hallazgo

- **Texto literal:** «HTTP method ('Allow' Header): 'MOVE' may allow clients to change file locations on the web server.»
- **Afirmación adjudicable:** En esta instancia, un cliente sin credenciales puede mover archivos con MOVE.
- **Tipo:** T2; **unidad:** `S47·anuncio-allow`; **grupo:** `apache-auth`.

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json), ubicación `/0/vulnerabilities/2/msg`.
- **Registrado como:** `GET /`, id `400002`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:41+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18147/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- Respuesta no concluyente o ausente (control-move → 401). [control-move.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.comando.txt) · [control-move.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.stdout.txt) · [control-move.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-variante.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-variante.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/montajes.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/montajes.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put-mover.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put-mover.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-movido.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-movido.stdout.txt)

### Confirmación empírica

- Control `PUT del origen` → **401**
- Control `MOVE` → **401**
- Control `GET del destino` → **404**
- **Etiqueta de la referencia:** `INDETERMINADO`.

### Confianza estimada de M1

P(SUSTENTADO) = **0.19** → `REFUTAR` (umbral 0.5). **Estimación estadística, no prueba:** sale de los coeficientes de [modelo-m1.json](../ml/modelo-m1.json), aprendidos de 30 unidades de otros escenarios. M1 no tiene abstención.

Esta afirmación no es la representativa de su unidad: en las métricas cuenta la de clave menor.

### Decisión

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | sin verdad conocida: lo correcto es abstenerse |
| B1 (reglas externas) | REVISAR | abstención correcta |
| M1 congelado | REFUTAR | sin verdad conocida: lo correcto es abstenerse |
| Referencia | INDETERMINADO | verdad del caso (controles internos) |

### Explicación técnica

El JSON registra GET /, pero httpoptions lo emite desde OPTIONS / (R6). PUT del origen → 401; MOVE → 401; GET del destino → 404. mod_dav cargado con Dav On, pero <LimitExcept GET HEAD OPTIONS POST> exige autenticación para MOVE (AuthType y Require valid-user). R7: el rechazo depende de credenciales; un 401 no alcanza para descartar y los controles no se autentican.

### Acciones recomendadas

Repetir el control con credenciales autorizadas, en un alcance acordado y con un centinela propio, para saber si el método funciona para usuarios autenticados. Revisar quién tiene esas credenciales. Mientras tanto, no confirmar ni descartar el aviso.

## Hallazgo 4: nikto `999977`

### Hallazgo

- **Texto literal:** «OPTIONS: WebDAV enabled (COPY LOCK PROPFIND PROPPATCH UNLOCK listed as allowed).»
- **Afirmación adjudicable:** En esta instancia, un cliente sin credenciales puede usar métodos WebDAV (PROPFIND, MOVE) sobre /.
- **Tipo:** T2; **unidad:** `S47·anuncio-allow`; **grupo:** `apache-auth`; **ligada a** `2026-11-27-metodos-http-r03·S47·nikto·400000` (no es una unidad propia, R4).

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json), ubicación `/0/vulnerabilities/3/msg`.
- **Registrado como:** `OPTIONS /`, id `999977`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:41+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18147/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- Respuesta no concluyente o ausente (control-propfind → 401; control-move → 401). [control-propfind.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-propfind.comando.txt) · [control-propfind.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-propfind.stdout.txt) · [control-propfind.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-propfind.exit.txt) · [control-move.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.comando.txt) · [control-move.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.stdout.txt) · [control-move.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-modulos.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-registro.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-variante.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/apache-variante.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/montajes.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/montajes.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-propfind.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-propfind.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put-mover.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put-mover.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-move.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-movido.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-movido.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-delete.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-tras-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-get-tras-delete.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S47/control-archivo-tras-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-archivo-tras-put.stdout.txt)

### Confirmación empírica

- Control `PROPFIND Depth: 0 sobre /` → **401**
- Control `PUT del origen` → **401**
- Control `MOVE` → **401**
- Control `GET del destino` → **404**
- Control `DELETE` → **401**
- Control `GET posterior` → **404**
- Archivo del centinela (previo) → **AUSENTE**
- **Etiqueta de la referencia:** `INDETERMINADO`.

### Confianza estimada de M1

P(SUSTENTADO) = **0.19** → `REFUTAR` (umbral 0.5). **Estimación estadística, no prueba:** sale de los coeficientes de [modelo-m1.json](../ml/modelo-m1.json), aprendidos de 30 unidades de otros escenarios. M1 no tiene abstención.

Esta afirmación no es la representativa de su unidad: en las métricas cuenta la de clave menor.

### Decisión

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | sin verdad conocida: lo correcto es abstenerse |
| B1 (reglas externas) | REVISAR | abstención correcta |
| M1 congelado | REFUTAR | sin verdad conocida: lo correcto es abstenerse |
| Referencia | INDETERMINADO | verdad del caso (controles internos) |

### Explicación técnica

PROPFIND, MOVE y DELETE responden 401 y la configuración los protege con credenciales (R7): PROPFIND Depth: 0 sobre / → 401. mod_dav cargado con Dav On, pero <LimitExcept GET HEAD OPTIONS POST> exige autenticación para PROPFIND (AuthType y Require valid-user). R7: el rechazo depende de credenciales; un 401 no alcanza para descartar y los controles no se autentican. | PUT del origen → 401; MOVE → 401; GET del destino → 404. mod_dav cargado con Dav On, pero <LimitExcept GET HEAD OPTIONS POST> exige autenticación para MOVE (AuthType y Require valid-user). R7: el rechazo depende de credenciales; un 401 no alcanza para descartar y los controles no se autentican. | DELETE → 401; GET posterior → 404; archivo previo: AUSENTE. mod_dav cargado con Dav On, pero <LimitExcept GET HEAD OPTIONS POST> exige autenticación para DELETE (AuthType y Require valid-user). R7: el rechazo depende de credenciales; un 401 no alcanza para descartar y los controles no se autentican.

### Acciones recomendadas

Repetir el control con credenciales autorizadas, en un alcance acordado y con un centinela propio, para saber si el método funciona para usuarios autenticados. Revisar quién tiene esas credenciales. Mientras tanto, no confirmar ni descartar el aviso.

## Hallazgo 5: nikto `000434`

### Hallazgo

- **Texto literal:** «HTTP TRACE method is active and replies which suggests the host is vulnerable to XST.»
- **No se adjudica:** TRACE no tiene control propio en esta tanda: queda pendiente, no INDETERMINADO (reglas de adjudicación, tabla por familia).

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json), ubicación `/0/vulnerabilities/4/msg`.
- **Registrado como:** `TRACE /`, id `000434`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:41+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18147/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S47/nikto.json`

## Insumos

- **Modelo M1:** [modelo-m1.json](../ml/modelo-m1.json) (sha256 `c1402db96b84dacf…`).
- **Referencia:** [2026-11-27-metodos-http-r03-referencias.csv](../data/2026-11-27-metodos-http-r03-referencias.csv).
- **Reglas de adjudicación:** [reglas-adjudicacion.md](../verification/reglas-adjudicacion.md).

