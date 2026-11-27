# Métodos HTTP anunciados frente a efectivos: S28–S31

**Resultado:** la hipótesis se cumplió en los dos grupos. Con el mismo `Allow` en cada par, Nikto (`httpoptions`) y Nmap (`http-methods`) emitieron los mismos avisos en el escenario que escribe y en el que rechaza. El control independiente sostiene los avisos en `S28`/`S30` y los refuta en `S29`/`S31`. La prueba activa de Nikto (`put_del_test`) acertó en los cuatro: avisó en `S28`/`S30` y no avisó en `S29`/`S31`. **Las etiquetas de este documento son propuestas y todavía no se incorporaron a ningún manifiesto ni CSV.**

La [corrida `r01`](../scans/evidencia/2026-11-26-metodos-http-r01/) se hizo en macOS (OrbStack, Docker 29.8.2) con Nikto 2.6.1 de Homebrew y Nmap 7.98 en contenedor ([digests](../scans/evidencia/2026-11-26-metodos-http-r01/digests.stdout.txt), [Nmap](../scans/evidencia/2026-11-26-metodos-http-r01/nmap-digest.stdout.txt), [configuración de Nikto](../scans/evidencia/2026-11-26-metodos-http-r01/nikto.conf.txt), [insumos](../scans/evidencia/2026-11-26-metodos-http-r01/insumos.stdout.txt)). Los puertos estaban publicados solo en `127.0.0.1`. El diseño está en [la matriz de escenarios](../docs/escenarios-metodos-http.md).

Comandos (los mismos en los cuatro escenarios, cambiando el puerto):

```
nikto -config <conf-temporal> -host http://127.0.0.1:18128/ -nocheck -nointeractive -nolookup -nossl \
  -Plugins 'httpoptions;put_del_test;report_json' -useragent SOR2-Nikto-metodos -timeout 5 \
  -Format json -output S28/nikto.json
docker run --rm --network host -v <S28>:/out instrumentisto/nmap@sha256:96f6ed19…0827 \
  -Pn -n -sT -sV --version-light -p 18128 --script http-methods \
  --script-args http.useragent=SOR2-Nmap-metodos -oN /out/nmap.txt -oX /out/nmap.xml 127.0.0.1
```

## Avisos observados y controles

Avisos tal como figuran en el JSON nativo ([inventario](../scans/evidencia/2026-11-26-metodos-http-r01/avisos-corregido.stdout.txt)). `method` y `url` son los del JSON.

| Esc. | `id` | `method` `url` | `msg` (literal) | Control | Etiqueta propuesta |
| --- | --- | --- | --- | --- | --- |
| `S28` | `999990` | `OPTIONS /` | OPTIONS: Allowed HTTP Methods: GET, HEAD, OPTIONS, PUT, DELETE . | `OPTIONS` → `204` con ese `Allow` | No adjudicar (condición) |
| `S28` | `400001` | `GET /` | HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server. | `PUT` → `201`; `GET` → `200` con el centinela; hash en el contenedor | `SUSTENTADO` |
| `S28` | `400000` | `GET /` | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | `DELETE` → `204`; `GET` → `404`; árbol final sin el archivo | `SUSTENTADO` |
| `S28` | `999995` | `PUT /nikto-test-ftEm3XNZ.html` | HTTP method 'PUT' allows clients to save files on the web server. | Ídem; el registro muestra el `PUT` de Nikto con `201` | `SUSTENTADO` |
| `S28` | `999994` | `DELETE /nikto-test-ftEm3XNZ.html` | HTTP method 'DELETE' allows clients to delete files on the web server. | Ídem; el archivo de Nikto no está en el árbol posterior | `SUSTENTADO` |
| `S29` | `999990` | `OPTIONS /` | OPTIONS: Allowed HTTP Methods: GET, HEAD, OPTIONS, PUT, DELETE . | Idéntico a `S28` | No adjudicar (condición) |
| `S29` | `400001` | `GET /` | HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server. | `PUT` → `405`; `GET` → `404`; archivo `AUSENTE`; sin `dav_methods` en `nginx -T` | `DESCARTADO` |
| `S29` | `400000` | `GET /` | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | `DELETE` → `405`; misma configuración | `DESCARTADO` |
| `S30` | `999990` | `OPTIONS /` | OPTIONS: Allowed HTTP Methods: OPTIONS, GET, HEAD, POST, DELETE, TRACE, PROPFIND, PROPPATCH, COPY, MOVE, LOCK, UNLOCK . | `OPTIONS` → `200`, mismo `Allow`, `DAV: 1,2` | No adjudicar (condición) |
| `S30` | `400000` | `GET /` | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | `DELETE` → `204`; `GET` → `404` | `SUSTENTADO` |
| `S30` | `400002` | `GET /` | HTTP method ('Allow' Header): 'MOVE' may allow clients to change file locations on the web server. | `PUT` → `201`; `MOVE` → `201`; `GET` del destino → `200` | `SUSTENTADO` |
| `S30` | `999977` | `OPTIONS /` | OPTIONS: WebDAV enabled (COPY LOCK PROPFIND PROPPATCH UNLOCK listed as allowed). | `PROPFIND` → `207`; `dav_module`/`dav_fs_module` cargados | `SUSTENTADO` (solo `PROPFIND` y `MOVE` controlados) |
| `S30` | `000434` | `TRACE /` | HTTP TRACE method is active and replies which suggests the host is vulnerable to XST. | Sin control propio en esta tanda | Fuera de la familia; no se adjudica |
| `S30` | `999995` | `PUT /nikto-test-fO58ADcK.html` | HTTP method 'PUT' allows clients to save files on the web server. | Centinela como en `S28`; `PUT` de Nikto → `201` | `SUSTENTADO` |
| `S30` | `999994` | `DELETE /nikto-test-fO58ADcK.html` | HTTP method 'DELETE' allows clients to delete files on the web server. | Ídem | `SUSTENTADO` |
| `S31` | `999990` | `OPTIONS /` | Idéntico a `S30`. | Idéntico a `S30` | No adjudicar (condición) |
| `S31` | `400000` | `GET /` | HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server. | `DELETE` → `403`; `LimitExcept … Require all denied` en la variante | `DESCARTADO` |
| `S31` | `400002` | `GET /` | HTTP method ('Allow' Header): 'MOVE' may allow clients to change file locations on the web server. | `PUT` y `MOVE` → `403`; destino `404` | `DESCARTADO` |
| `S31` | `999977` | `OPTIONS /` | OPTIONS: WebDAV enabled (COPY LOCK PROPFIND PROPPATCH UNLOCK listed as allowed). | `PROPFIND` → `403`; `mod_dav` cargado y `Dav On` | `DESCARTADO` (discutible, ver abajo) |
| `S31` | `000434` | `TRACE /` | HTTP TRACE method is active and replies which suggests the host is vulnerable to XST. | Sin control propio | Fuera de la familia; no se adjudica |

Sin aviso, con cobertura acreditada en el [registro](../scans/evidencia/2026-11-26-metodos-http-r01/S29/cobertura.stdout.txt): `999995`/`999994` en `S29` (`PUT` de Nikto → `405`) y en `S31` (`PUT` de Nikto → `403`). En `S30`/`S31` no hubo `400001`: `mod_dav` no lista `PUT` para la colección `/`, aunque `S30` acepta `PUT` sobre archivos (falso negativo de la heurística por cabecera, cubierto por `put_del_test`).

Nmap coincidió con el `Allow` en los cuatro escenarios ([S28](../scans/evidencia/2026-11-26-metodos-http-r01/S28/nmap.txt), [S29](../scans/evidencia/2026-11-26-metodos-http-r01/S29/nmap.txt), [S30](../scans/evidencia/2026-11-26-metodos-http-r01/S30/nmap.txt), [S31](../scans/evidencia/2026-11-26-metodos-http-r01/S31/nmap.txt)): «Potentially risky methods: PUT DELETE» en Nginx y «DELETE TRACE PROPFIND PROPPATCH COPY MOVE LOCK UNLOCK» en Apache. La coincidencia entre herramientas no es evidencia independiente: ambas leen la misma cabecera.

Recuento propuesto (sin `999990` ni `000434`): **9 `SUSTENTADO` y 5 `DESCARTADO`** en dos grupos. Los avisos de un mismo escenario no son independientes entre sí.

## Advertencias metodológicas

- **Lo refutable es la implicancia, no la frase.** `999990` reproduce la cabecera y es literalmente cierto en los cuatro escenarios. `999977` dice «listed as allowed», también cierto. `400000`–`400002` usan «could/may allow», que casi no se puede falsear. Los `DESCARTADO` propuestos refutan la afirmación operativa definida en la matriz («un cliente puede guardar/borrar/mover archivos en esta instancia»). Antes de incorporarlos hay que fijar esa regla de lectura y aplicarla igual a las familias anteriores.
- **`999977` en `S31` es el caso más débil.** `mod_dav` está cargado y `Dav On`, así que «WebDAV habilitado» en sentido de configuración es verdadero; lo falso es que sus métodos sean utilizables. Alternativa: `INDETERMINADO` o excluirlo.
- **`999990` mezcla métodos efectivos y rechazados** (GET/HEAD/OPTIONS funcionan en `S29`/`S31`); se propone tratarlo como condición y no como clase.
- **Vínculo con la petición.** El JSON registra `400000`–`400002` como `GET /`, aunque surgen del `OPTIONS /` (el plugin llama a `add_vulnerability` sin método ni URL). El vínculo se apoya en el código del plugin y en el `999990` del mismo reporte. `999977` llega como número y no como cadena en el JSON.
- **Anuncio artificial en Nginx.** Nginx no responde `OPTIONS`; el `Allow` de `S28` y `S29` está escrito a mano en la configuración. En Apache el anuncio es el nativo de `mod_dav`, que no consulta la autorización.
- **Riesgo de fuga para M1.** La presencia de `999995`/`999994` en el mismo reporte separa los pares de forma trivial. Si M1 la usa, hay que declararlo como variable entre avisos y no confundirlo con información del control.
- **Entorno y nombre de corrida.** La corrida se llamó `2026-11-26` por indicación, pero los registros dicen `2026-11-27T03:04Z`–`03:05Z` (UTC). El entorno (macOS, Nikto de Homebrew, Apache Debian) difiere de las corridas previas en Debian. Nikto envió `Host: 127.0.0.1` sin puerto; con un único servidor por defecto no afecta.
- **Inventario de avisos.** El script terminó con código `1` solo porque el paso [`avisos`](../scans/evidencia/2026-11-26-metodos-http-r01/avisos.stderr.txt) falló al recibir el `id` numérico `999977`. Se corrigió el script y se generó [`avisos-corregido`](../scans/evidencia/2026-11-26-metodos-http-r01/avisos-corregido.comando.txt) a partir de los mismos JSON, sin sobrescribir el original. Los demás pasos terminaron con `0`.

> **Nota posterior (reglas de adjudicación).** Con [`verification/reglas-adjudicacion.md`](../verification/reglas-adjudicacion.md), `999990` se adjudica como afirmación **T1** («`OPTIONS /` anuncia esa lista en `Allow`») y queda `SUSTENTADO` en los cuatro escenarios. El recuento de la familia pasa a 13 `SUSTENTADO` y 5 `DESCARTADO`. Las métricas que valen son las de [`comparacion-familias.md`](comparacion-familias.md), que separan T1 de T2 y cuentan por unidad.
