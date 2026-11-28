# Reporte técnico: S48 · `2026-11-27-metodos-http-r03`

Generado con `uv run python -B -m reports.generar 2026-11-27-metodos-http-r03 S48`. Familia: **Métodos HTTP**. Evidencia: [scans/evidencia/2026-11-27-metodos-http-r03/S48/](../scans/evidencia/2026-11-27-metodos-http-r03/S48/).

**Escenario reservado.** Se adquirió después de congelar M1 en [ml/modelo-m1.json](../ml/modelo-m1.json): M1 no lo vio al entrenar, así que su confianza es una estimación fuera de muestra.

## Resumen

| # | Hallazgo (literal) | Tipo | B0 | B1 | M1 congelado | Referencia |
| --- | --- | :-: | --- | --- | --- | --- |
| 1 | OPTIONS: Allowed HTTP Methods: GET, HEAD, OPTIONS, PUT, DELETE . | T1 | CONFIRMAR | CONFIRMAR | no aplica (T1) | SUSTENTADO |
| 2 | HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server. | T2 | CONFIRMAR | REFUTAR | REFUTAR (P=0.12) | DESCARTADO |
| 3 | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | T2 | CONFIRMAR | REFUTAR | REFUTAR (P=0.12) | DESCARTADO |

## Servicio

- **Activo:** `127.0.0.1`, puerto `18148/tcp`, servicio `http` (origen: manifiesto).
- **Producto según Nmap `-sV`:** nginx 1.30.7 (método `probed`; [nmap.xml](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nmap.xml)). Es lo que dice el escáner, no un dato verificado.
- **Nmap `http-methods`:** Supported Methods: GET HEAD OPTIONS PUT DELETE; Potentially risky methods: PUT DELETE. No se adjudica: lee el mismo `Allow` que Nikto.

## Hallazgo 1: nikto `999990`

### Hallazgo

- **Texto literal:** «OPTIONS: Allowed HTTP Methods: GET, HEAD, OPTIONS, PUT, DELETE .»
- **Afirmación adjudicable:** OPTIONS / anuncia en Allow la lista GET, HEAD, OPTIONS, PUT, DELETE.
- **Tipo:** T1; **unidad:** `S48·anuncio-allow`; **grupo:** `nginx-limit`.

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.json), ubicación `/0/vulnerabilities/0/msg`.
- **Registrado como:** `OPTIONS /`, id `999990`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:52+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18148/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- OPTIONS / → 204 con Allow: GET, HEAD, OPTIONS, PUT, DELETE. [curl-options.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/curl-options.comando.txt) · [curl-options.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/curl-options.stdout.txt) · [curl-options.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/curl-options.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S48/curl-options.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/curl-options.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/nginx-config.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nginx-config.stdout.txt)

### Confirmación empírica

- Control `OPTIONS /` → **204 con Allow: GET, HEAD, OPTIONS, PUT, DELETE**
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

T1: OPTIONS / → 204 con Allow: GET, HEAD, OPTIONS, PUT, DELETE; nginx -T escribe ese Allow con add_header ante OPTIONS. Afirma el anuncio, no que esos métodos funcionen.

### Acciones recomendadas

Ninguna sobre este aviso: el atributo se reproduce, pero no prueba que la operación funcione. La acción depende de las afirmaciones T2 del mismo escenario.

## Hallazgo 2: nikto `400001`

### Hallazgo

- **Texto literal:** «HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server.»
- **Afirmación adjudicable:** En esta instancia, un cliente sin credenciales puede guardar archivos con PUT.
- **Tipo:** T2; **unidad:** `S48·anuncio-allow`; **grupo:** `nginx-limit`.

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.json), ubicación `/0/vulnerabilities/1/msg`.
- **Registrado como:** `GET /`, id `400001`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:52+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18148/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- La operación afirmada se rechazó (control-put → 403). [control-put.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.comando.txt) · [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.stdout.txt) · [control-put.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S48/nginx-config.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nginx-config.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/montajes.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/montajes.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-get-tras-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-get-tras-put.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-archivo-tras-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-archivo-tras-put.stdout.txt)

### Confirmación empírica

- Control `PUT` → **403**
- Control `GET` → **404**
- Archivo del centinela (en el contenedor) → **AUSENTE**
- **Etiqueta de la referencia:** `DESCARTADO`.

### Confianza estimada de M1

P(SUSTENTADO) = **0.12** → `REFUTAR` (umbral 0.5). **Estimación estadística, no prueba:** sale de los coeficientes de [modelo-m1.json](../ml/modelo-m1.json), aprendidos de 30 unidades de otros escenarios. M1 no tiene abstención.

Esta afirmación no es la representativa de su unidad: en las métricas cuenta la de clave menor.

### Decisión

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | error |
| B1 (reglas externas) | REFUTAR | acierto |
| M1 congelado | REFUTAR | acierto |
| Referencia | DESCARTADO | verdad del caso (controles internos) |

### Explicación técnica

El JSON registra GET /, pero httpoptions lo emite desde OPTIONS / (R6). PUT → 403; GET → 404; archivo en el contenedor: AUSENTE. nginx -T habilita PUT en dav_methods, pero limit_except GET OPTIONS con deny all lo rechaza sin depender de credenciales. El docroot es un tmpfs del usuario del servidor: el rechazo no se debe a permisos.

### Acciones recomendadas

No hay acción sobre los métodos: el anuncio no se corresponde con la operación. Opcional: alinear `Allow` con lo que el servidor ejecuta para no generar el aviso. Registrar el falso positivo con la evidencia del control.

## Hallazgo 3: nikto `400000`

### Hallazgo

- **Texto literal:** «HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server.»
- **Afirmación adjudicable:** En esta instancia, un cliente sin credenciales puede borrar archivos con DELETE.
- **Tipo:** T2; **unidad:** `S48·anuncio-allow`; **grupo:** `nginx-limit`.

### Procedencia

- **Herramienta:** nikto; **reporte nativo:** [nikto.json](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.json), ubicación `/0/vulnerabilities/2/msg`.
- **Registrado como:** `GET /`, id `400000`.
- **Fecha del escaneo (UTC):** 2026-11-27T23:05:52+00:00.
- **Comando** ([nikto.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.comando.txt)): `timeout 90s /home/santiago/sor2-r03.uqdjmt09/bin/nikto -config /tmp/tmp.WODYzCz1fI/nikto.conf -host http://127.0.0.1:18148/ -nocheck -nointeractive -nolookup -nossl -Plugins httpoptions\;put_del_test\;report_json -useragent SOR2-Nikto-metodos -timeout 5 -Format json -output /home/santiago/sor2-r03.uqdjmt09/scans/evidencia/2026-11-27-metodos-http-r03/S48/nikto.json`

### Comprobaciones

Controles externos (los que usa B1, visibles para cualquier revisor):

- La operación afirmada se rechazó (control-delete → 403). [control-delete.comando.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-delete.comando.txt) · [control-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-delete.stdout.txt) · [control-delete.exit.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-delete.exit.txt)

Evidencia de la referencia: los mismos controles externos más los internos (configuración efectiva, montajes, árbol, archivo en el contenedor y registros), que B1 no lee:

- [scans/evidencia/2026-11-27-metodos-http-r03/S48/nginx-config.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/nginx-config.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/montajes.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/montajes.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-delete.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-get-tras-delete.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-get-tras-delete.stdout.txt)
- [scans/evidencia/2026-11-27-metodos-http-r03/S48/control-archivo-tras-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-archivo-tras-put.stdout.txt)

### Confirmación empírica

- Control `DELETE` → **403**
- Control `GET posterior` → **404**
- Archivo del centinela (previo) → **AUSENTE**
- **Etiqueta de la referencia:** `DESCARTADO`.

### Confianza estimada de M1

P(SUSTENTADO) = **0.12** → `REFUTAR` (umbral 0.5). **Estimación estadística, no prueba:** sale de los coeficientes de [modelo-m1.json](../ml/modelo-m1.json), aprendidos de 30 unidades de otros escenarios. M1 no tiene abstención.

### Decisión

| Método | Decisión | Lectura |
| --- | --- | --- |
| B0 (aceptar todo) | CONFIRMAR | error |
| B1 (reglas externas) | REFUTAR | acierto |
| M1 congelado | REFUTAR | acierto |
| Referencia | DESCARTADO | verdad del caso (controles internos) |

### Explicación técnica

El JSON registra GET /, pero httpoptions lo emite desde OPTIONS / (R6). DELETE → 403; GET posterior → 404; archivo previo: AUSENTE. nginx -T habilita DELETE en dav_methods, pero limit_except GET OPTIONS con deny all lo rechaza sin depender de credenciales. El docroot es un tmpfs del usuario del servidor: el rechazo no se debe a permisos.

### Acciones recomendadas

No hay acción sobre los métodos: el anuncio no se corresponde con la operación. Opcional: alinear `Allow` con lo que el servidor ejecuta para no generar el aviso. Registrar el falso positivo con la evidencia del control.

## Insumos

- **Modelo M1:** [modelo-m1.json](../ml/modelo-m1.json) (sha256 `c1402db96b84dacf…`).
- **Referencia:** [2026-11-27-metodos-http-r03-referencias.csv](../data/2026-11-27-metodos-http-r03-referencias.csv).
- **Reglas de adjudicación:** [reglas-adjudicacion.md](../verification/reglas-adjudicacion.md).

