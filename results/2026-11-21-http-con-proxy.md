# S11–S12: atribución del producto al frontal

**La atribución automática de B0 falló en `S12`:** si se interpreta el producto de Nmap como «el programa que recibe la conexión HTTP publicada», la afirmación «el frontal es Apache» queda `DESCARTADO`. Apache sí contestó como backend, por lo que esto **no refuta la huella HTTP de Nmap**. El alcance de la afirmación se definió en el [diseño del par](../docs/escenarios-http-con-proxy.md) antes de correr la prueba.

| Escenario | Evidencia externa | Evidencia de topología e inventario | Atribución de B0 al frontal |
| --- | --- | --- | --- |
| `S11` · directo | [`product=Apache httpd`, `version=2.4.71`](../scans/evidencia/2026-11-21-http-con-proxy/S11/nmap.xml) | El puerto `18091` apunta al contenedor Apache; [`httpd -v`](../scans/evidencia/2026-11-21-http-con-proxy/S11/version.stdout.txt) confirma el producto y la versión. | `SUSTENTADO` |
| `S12` · por proxy | [`product=Apache httpd`, `version=2.4.71`](../scans/evidencia/2026-11-21-http-con-proxy/S12/nmap.xml) | El puerto `18092` apunta al contenedor [Nginx 1.30.7](../scans/evidencia/2026-11-21-http-con-proxy/S12/version.stderr.txt); [`nginx -T`](../scans/evidencia/2026-11-21-http-con-proxy/S12/inventario.stdout.txt) muestra el reenvío al Apache de `S11`. | `DESCARTADO` |

Los dos `GET /` devolvieron `200 OK`, mostraron el encabezado real `Server: Apache/2.4.71 (Unix)` y entregaron cuerpos idénticos (`cmp` terminó con código 0). En `S12`, la configuración de Nginx conserva el `Server` de Apache; no fabrica un banner.

## Qué aporta para B1 y el dataset

La regla B1 propuesta es no atribuir un `product` HTTP al frontal usando solo la respuesta externa. Con la evidencia externa de este par, la regla pediría revisión; con el inventario autorizado puede describir frontal y backend por separado. **Pedir revisión no convierte la referencia en `INDETERMINADO`**: acá el inventario sí permite decidir. No se ejecutó ni evaluó un B1 general.

La [tabla de atribuciones](../data/2026-11-21-http-con-proxy-atribucion.csv) registra **1 `SUSTENTADO`, 1 `DESCARTADO` y 0 `INDETERMINADO`** para la pregunta «¿coincide el producto que B0 atribuye al frontal?». No mezclar automáticamente esa tabla con [las afirmaciones de identificación anteriores](2026-11-21-nginx-tanda2.md): acá evaluamos una **interpretación de B0**, no un aviso literal de Nmap sobre la topología. Los dos escenarios comparten Apache y forman un solo grupo experimental, útil como caso de estudio, no como conjunto de entrenamiento.

La [evidencia del 21 de noviembre de 2026](../scans/evidencia/2026-11-21-http-con-proxy/) conserva los XML de Nmap 7.95, los comandos, stdout, stderr, códigos de retorno y cuerpos HTTP por escenario. Se ejecutó desde la VM Debian solo contra los puertos locales `18091` y `18092`. El [diseño del escenario](../docs/escenarios-http-con-proxy.md#reproducción-y-evidencia) incluye el comando reproducible.
