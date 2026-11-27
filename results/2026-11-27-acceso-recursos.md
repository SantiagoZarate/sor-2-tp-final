# Acceso a un recurso existente: S26–S27

En Debian, el mismo `/README.md` se sirvió públicamente en `S26` y exigió autenticación Basic en `S27`. Nmap 7.95 observó el desafío en `S27`; en `S26` consultó la misma ruta y no reportó un desafío.

| Escenario | Control sin credenciales | Control con credencial de prueba | `http-auth` de Nmap |
| --- | --- | --- | --- |
| `S26` · público | [`200` y el documento](../scans/evidencia/2026-11-27-acceso-recursos-r01/S26/curl-anonimo.stdout.txt) | No hizo falta. | [XML sin desafío](../scans/evidencia/2026-11-27-acceso-recursos-r01/S26/nmap.xml); el [registro, línea 20](../scans/evidencia/2026-11-27-acceso-recursos-r01/S26/acceso.stdout.txt#L20), confirma el `GET` y el `200`. |
| `S27` · protegido | [`401` con `WWW-Authenticate: Basic`](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/curl-anonimo.stdout.txt) | [`200` y el mismo documento](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/curl-autenticado.stdout.txt). | [XML, líneas 13–19](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/nmap.xml#L13-L19): `401 Unauthorized`, esquema `Basic`, realm `Documento del laboratorio`. El [registro, línea 21](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/acceso.stdout.txt#L21), vincula el resultado a `GET /README.md`. |

El [inventario de `S26`](../scans/evidencia/2026-11-27-acceso-recursos-r01/S26/archivo.stdout.txt) y el [de `S27`](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/archivo.stdout.txt) tienen la misma huella SHA-256. Los controles compararon byte por byte las dos respuestas exitosas con el documento. `GET /README.md` tuvo el mismo alcance en Nmap y en el control anónimo: HTTP, Host con puerto, método y ruta. La política aparece en el [`nginx -T` de `S26`](../scans/evidencia/2026-11-27-acceso-recursos-r01/S26/nginx-config.stdout.txt) y el [de `S27`](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/nginx-config.stdout.txt).

La observación de Nmap sobre el desafío de `S27` está **sustentada**. Describe una protección observada y se conserva aparte de los avisos de problemas que se usan para el dataset actual. En `S26` no hay una afirmación que refutar. La tanda aporta **cero `DESCARTADO`**.

La [evidencia original](../scans/evidencia/2026-11-27-acceso-recursos-r01/) incluye los comandos, salidas, estados de retorno y XML nativos. La credencial efímera se eliminó al finalizar y los contenedores del piloto quedaron detenidos. La [matriz de la tanda](../docs/escenarios-acceso-y-tls.md) incluye las instrucciones de reproducción y remite por separado a los controles HTTPS archivados.
