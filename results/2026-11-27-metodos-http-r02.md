# Métodos HTTP anunciados frente a efectivos: réplica `r02` (S28–S31)

**Resultado:** la réplica en la VM Debian reprodujo `r01` aviso por aviso. Nikto emitió los mismos 20 avisos (mismos `id`, `method`, `url` y `msg`, salvo el nombre aleatorio de `/nikto-test-*.html`), los controles dieron los mismos códigos y la referencia asignó las mismas etiquetas: **13 `SUSTENTADO` y 5 `DESCARTADO`** sobre 18 afirmaciones, igual que en `r01`. B1 confirma las 13 y refuta las 5. Como `r02` repite los mismos escenarios, no agrega unidades: la familia sigue teniendo seis unidades (`S28`–`S31` × mecanismo).

La [corrida `r02`](../scans/evidencia/2026-11-27-metodos-http-r02/) se hizo en la VM Debian 13 arm64 del laboratorio (Docker Engine 29.10.0, Compose v5.8.0), con Nikto 2.6.1 del tarball y Nmap 7.95 local, entre `2026-11-27T04:53Z` y `04:55Z` (UTC). Los puertos estaban publicados solo en `127.0.0.1`. El entorno, las imágenes y la diferencia de `Id` de imagen están en [la matriz de escenarios](../docs/escenarios-metodos-http.md#réplica-r02-en-la-vm-debian) y en [`entorno.txt`](../scans/evidencia/2026-11-27-metodos-http-r02/entorno.txt), [`digests`](../scans/evidencia/2026-11-27-metodos-http-r02/digests.stdout.txt), [`nmap-version`](../scans/evidencia/2026-11-27-metodos-http-r02/nmap-version.stdout.txt), [`nmap-paquete`](../scans/evidencia/2026-11-27-metodos-http-r02/nmap-paquete.stdout.txt), [`nikto.conf.txt`](../scans/evidencia/2026-11-27-metodos-http-r02/nikto.conf.txt) e [`insumos`](../scans/evidencia/2026-11-27-metodos-http-r02/insumos.stdout.txt).

Comando de adquisición, desde el directorio de trabajo de la VM:

```
PATH=<trabajo>/bin:$PATH bash scans/adquirir-metodos-http.sh . scans/evidencia/2026-11-27-metodos-http-r02
```

Por escenario (cambiando el puerto):

```
timeout 90s <trabajo>/bin/nikto -config <conf-temporal> -host http://127.0.0.1:18128/ -nocheck -nointeractive \
  -nolookup -nossl -Plugins 'httpoptions;put_del_test;report_json' -useragent SOR2-Nikto-metodos -timeout 5 \
  -Format json -output S28/nikto.json
timeout 180s /usr/bin/nmap -Pn -n -sT -sV --version-light -p 18128 --script http-methods \
  --script-args http.useragent=SOR2-Nmap-metodos -oN S28/nmap.txt -oX S28/nmap.xml 127.0.0.1
```

El script terminó con código `0`; todos los pasos archivados terminaron con `0` y `compose-down` bajó los contenedores del proyecto `sor2-2026-11-27-metodos-http-r02`.

## Avisos observados, controles y adjudicación

[Inventario de avisos](../scans/evidencia/2026-11-27-metodos-http-r02/avisos.stdout.txt); etiquetas en el [CSV de referencia de `r02`](../data/2026-11-27-metodos-http-r02-referencias.csv).

| Esc. | `id` | `method` `url` | Control `r02` | `r01` | `r02` | B1 |
| --- | --- | --- | --- | --- | --- | --- |
| `S28` | `999990` | `OPTIONS /` | `OPTIONS` → `204`, `Allow: GET, HEAD, OPTIONS, PUT, DELETE` | `SUSTENTADO` (T1) | `SUSTENTADO` (T1) | `CONFIRMAR` |
| `S28` | `400001` | `GET /` | `PUT` → `201`; `GET` → `200`, hash igual en el contenedor | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S28` | `400000` | `GET /` | `DELETE` → `204`; `GET` → `404` | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S28` | `999995` | `PUT /nikto-test-ILFwOBB9.html` | Centinela como arriba; `PUT` de Nikto → `201` en el registro | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S28` | `999994` | `DELETE /nikto-test-ILFwOBB9.html` | Ídem; el archivo de Nikto no queda en el árbol | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S29` | `999990` | `OPTIONS /` | Idéntico a `S28` | `SUSTENTADO` (T1) | `SUSTENTADO` (T1) | `CONFIRMAR` |
| `S29` | `400001` | `GET /` | `PUT` → `405`; `GET` → `404`; archivo `AUSENTE`; sin `dav_methods` | `DESCARTADO` | `DESCARTADO` | `REFUTAR` |
| `S29` | `400000` | `GET /` | `DELETE` → `405` | `DESCARTADO` | `DESCARTADO` | `REFUTAR` |
| `S30` | `999990` | `OPTIONS /` | `OPTIONS` → `200`, mismo `Allow` que el aviso, `DAV: 1,2` | `SUSTENTADO` (T1) | `SUSTENTADO` (T1) | `CONFIRMAR` |
| `S30` | `400000` | `GET /` | `DELETE` → `204`; `GET` → `404` | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S30` | `400002` | `GET /` | `PUT` → `201`; `MOVE` → `201`; destino → `200` con el centinela | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S30` | `999977` | `OPTIONS /` | `PROPFIND` → `207`; `MOVE` → `201` (ligada a `400000`) | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S30` | `999995` | `PUT /nikto-test-qTKlpxKT.html` | `PUT` de Nikto → `201` | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S30` | `999994` | `DELETE /nikto-test-qTKlpxKT.html` | Ídem | `SUSTENTADO` | `SUSTENTADO` | `CONFIRMAR` |
| `S31` | `999990` | `OPTIONS /` | Idéntico a `S30` | `SUSTENTADO` (T1) | `SUSTENTADO` (T1) | `CONFIRMAR` |
| `S31` | `400000` | `GET /` | `DELETE` → `403`; `LimitExcept … Require all denied` | `DESCARTADO` | `DESCARTADO` | `REFUTAR` |
| `S31` | `400002` | `GET /` | `PUT` y `MOVE` → `403`; destino `404` | `DESCARTADO` | `DESCARTADO` | `REFUTAR` |
| `S31` | `999977` | `OPTIONS /` | `PROPFIND`, `MOVE` y `DELETE` → `403` (ligada a `400000`) | `DESCARTADO` | `DESCARTADO` | `REFUTAR` |

`000434` (TRACE) volvió a aparecer en `S30` y `S31` y queda excluido, como en `r01`. Sin aviso, con cobertura acreditada en el registro: `999995`/`999994` en `S29` (`PUT` de Nikto → `405`) y en `S31` (`PUT` de Nikto → `403`).

Nmap 7.95 local informó lo mismo que Nmap 7.98 en `r01`: «Supported Methods: GET HEAD OPTIONS PUT DELETE» y «Potentially risky methods: PUT DELETE» en Nginx; la lista de `mod_dav` y «DELETE TRACE PROPFIND PROPPATCH COPY MOVE LOCK UNLOCK» en Apache ([S28](../scans/evidencia/2026-11-27-metodos-http-r02/S28/nmap.txt), [S29](../scans/evidencia/2026-11-27-metodos-http-r02/S29/nmap.txt), [S30](../scans/evidencia/2026-11-27-metodos-http-r02/S30/nmap.txt), [S31](../scans/evidencia/2026-11-27-metodos-http-r02/S31/nmap.txt)). Como en `r01`, no se adjudica.

## Diferencias con `r01` y advertencias

- **Sin cambios de comportamiento.** Lo único que varió entre corridas fue el entorno de ejecución (sistema, Nikto, versión de Nmap y la forma de lanzar Nmap) y el nombre aleatorio del archivo de prueba de Nikto. Las imágenes son las mismas (`RepoDigests` iguales, `linux/arm64`).
- **`inode64` en los montajes.** La primera regeneración de la referencia de `r02` dio `INDETERMINADO` en los cinco avisos de `S29`/`S31`: el criterio que acredita que el docroot es un `tmpfs` escribible exigía que `gid=` fuera la última opción, y el kernel de la VM agrega `inode64`. Era un defecto del lector, no de la evidencia: se corrigió para comparar el conjunto de opciones y la referencia de `r01` quedó idéntica.
- **Réplica, no grupo nuevo.** Las 18 filas de `r02` comparten unidad con las de `r01`; la comparación por unidad no gana independencia con esta corrida. Lo que aporta es la reproducibilidad de los avisos y de los controles en otro entorno.
- **Hora.** Los registros dicen `2026-11-27T04:53Z`–`04:55Z` (UTC). Nikto volvió a enviar `Host: 127.0.0.1` sin puerto, sin efecto con un único servidor por defecto.
