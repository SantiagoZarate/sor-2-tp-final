# S11–S12: identificación de HTTP directo y por proxy

La pregunta de esta tanda es: **¿podemos identificar qué componente atiende la conexión HTTP publicada?** La identidad de ese componente y la del servidor que generó la respuesta no siempre coinciden.

| ID | Endpoint en Debian | Quién recibe la conexión HTTP | Quién genera `GET /` |
| --- | --- | --- | --- |
| `S11` | `http://127.0.0.1:18091/` | Apache HTTP Server | El mismo Apache |
| `S12` | `http://127.0.0.1:18092/` | Nginx | El Apache de `S11` |

[Compose](../lab/http-con-proxy/compose.yaml) publica ambos puertos solo en el loopback. Nginx reenvía a Apache dentro de la red de Compose y deja pasar el verdadero encabezado `Server` de Apache. No se inventa ningún banner ni se cambia Nmap. Los dos endpoints consultan la misma página, así que cada par de observaciones comparte backend: no distribuirlas entre entrenamiento y prueba como si fueran independientes.

## Por qué sumamos Apache

Nginx puede servir archivos locales y actuar como proxy inverso sin Apache. En `S11`–`S12` usamos Apache **como un producto distinto**, para separar la identidad del frontal de la del servidor que genera la respuesta:

```text
S11  cliente → Apache → página
S12  cliente → Nginx → el mismo Apache → la misma página
```

En `S12`, el cliente se conecta a Nginx y Nginx, a su vez, se conecta a Apache. Si usáramos Nginx en ambos roles, una identificación de «Nginx» acertaría a nivel de producto aunque la huella viniera del backend. Apache hace visible esa diferencia en este experimento; **no reemplaza a Nginx en `S01`–`S10`**.

## Un virtual host no es un proxy inverso

| Decisión | En Apache | En Nginx |
| --- | --- | --- |
| Qué configuración atiende la solicitud | `<VirtualHost>`: por ejemplo, entre los candidatos para la dirección y el puerto, compara el nombre de `Host` con `ServerName` o `ServerAlias`. | Bloque `server`: usa el puerto de `listen` y, para HTTP por nombre, compara `Host` con `server_name`. |
| Servir archivos locales | `DocumentRoot` indica dónde están los archivos del sitio. | `root` indica la raíz de archivos del sitio. |
| Reenviar la solicitud | `ProxyPass` puede enviar las solicitudes de una ruta a otro servicio. | `proxy_pass` puede enviar las solicitudes de una ubicación a otro servicio. |

Un virtual host **selecciona la configuración**; no crea por sí solo una segunda conexión. Por ejemplo, Apache puede servir dos sitios locales con dos bloques `<VirtualHost>` en el mismo puerto. También puede servir uno localmente y reenviar el otro a un backend, pero el reenvío ocurre por la configuración de proxy, no por el virtual host en sí.

**En este par no probamos selección por hostname.** Elegimos el recorrido por el puerto publicado: `18091` va directo a Apache; `18092` va a Nginx, cuyo `proxy_pass` reenvía a Apache.

## Qué se evalúa antes de ver el resultado

1. **Salida literal de Nmap.** Conservar `name`, `product`, `version` y el método tal como figuran en el XML; la ausencia de un campo no es un valor refutado. Si Nmap identifica Apache en `S12`, esa huella es compatible con el backend real. El campo `product` no afirma por sí solo en qué tramo se originó la huella.
2. **Atribución al componente frontal.** Para esta comparación acotada, B0 toma `service/@product`, si lo hay, como el producto frontal. La referencia para esta afirmación se determina por el puerto publicado, el inventario del contenedor y la configuración del proxy, no por el banner. Si B0 atribuye Apache al frontal de `S12`, esa **atribución** queda `DESCARTADO`: el frontal es Nginx. No se etiqueta como falsa la presencia de Apache detrás de Nginx. Si falta el producto en el XML, no se fabrica una afirmación.
3. **Regla B1 de alcance.** No atribuir el producto al frontal cuando la única evidencia es una respuesta que podría venir del backend. Marcar para revisión si no se puede distinguir el tramo; con evidencia autorizada de topología, identificar ambos componentes por separado. La abstención de B1 no modifica la etiqueta de referencia si el inventario sí permite determinarla. Esta regla es específica del ejercicio, no una evaluación general de B1.

## Reproducción y evidencia

Desde la raíz del repo en la VM Debian, con Docker Compose y Nmap:

```bash
bash scans/adquirir-http-con-proxy.sh . scans/evidencia/otra-corrida-http-con-proxy
```

El script levanta solo `sor2-proxy`, verifica el vínculo entre los servicios y sus puertos, y guarda `nmap.xml`, `curl`, los cuerpos HTTP y el inventario de ambos contenedores. Usa un directorio nuevo y guarda comando, stdout, stderr y código de retorno por escenario. Si la copia del sitio se hizo con permisos restrictivos, asegurate de que Apache pueda leer el HTML antes de interpretar la corrida.

El [reporte de la corrida en Debian](../results/2026-11-21-http-con-proxy.md) muestra que ambos endpoints devolvieron `200 OK`, la misma página y el mismo banner de Apache. Nmap identificó Apache en ambos. En `S12`, la etiqueta `DESCARTADO` corresponde a la **atribución de Apache al frontal**, no a la observación de que Apache generó la respuesta.

La [variante `S13`](escenario-s13-evidencia-limitada.md) mantiene la pregunta sobre el frontal, pero registra por separado lo que se puede concluir solo con HTTP y lo que se resuelve con inventario.
