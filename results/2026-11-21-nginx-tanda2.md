# Segunda tanda Nginx: identificación y TLS

El 21 de noviembre de 2026 levantamos `S07`–`S10` en Debian. En la [corrida válida `r02`](../scans/evidencia/2026-11-21-nginx-tanda2-r02/), los cuatro escenarios devolvieron `200 OK`. Nmap identificó correctamente el producto en `S07` y `S08`, y solo dio la versión en `S07`. Las pruebas directas de TLS diferenciaron los dos perfiles tal como esperábamos.

## S07–S08: identificación de Nginx

| ID | `Server` en `GET /` | Inventario (`nginx -v`) | Nmap 7.95 |
| --- | --- | --- | --- |
| `S07` | `nginx/1.30.7` | `nginx/1.30.7` | [`name=http`, `product=nginx`, `version=1.30.7`](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S07/nmap.xml) |
| `S08` | `nginx` | `nginx/1.30.7` | [`name=http`, `product=nginx`, sin atributo `version`](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S08/nmap.xml) |

Separando **producto** y **versión**, hay **3 afirmaciones `SUSTENTADO`**, 0 `DESCARTADO` y 0 `INDETERMINADO`. Son tres afirmaciones de dos observaciones del mismo par, no tres ejemplos independientes. En `S08` la versión quedó **no identificada por Nmap**, no refutada: no hubo afirmación de versión que etiquetar. `name=http` y el estado del puerto se conservaron en el XML, pero el etiquetado de esta ronda se limitó a producto y versión.

## S09–S10: negociación TLS

| ID | TLS 1.2 | TLS 1.3 | Política de laboratorio «solo TLS 1.3» |
| --- | --- | --- | --- |
| `S09` | [Aceptado; certificado verificado](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S09/tls1_2.stderr.txt) | [Aceptado; certificado verificado](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S09/tls1_3.stderr.txt) | No cumple |
| `S10` | [Rechazado con `alert protocol version`](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S10/tls1_2.stderr.txt) | [Aceptado; certificado verificado](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S10/tls1_3.stderr.txt) | Cumple |

Se usó el mismo cliente OpenSSL 3.5.7 y el mismo certificado de laboratorio. El cliente negoció TLS 1.2 en `S09` y recibió en `S10` la alerta explícita de versión, no un timeout ni un error de confianza. En ambos endpoints negoció TLS 1.3 con validación de nombre y certificado; `nginx -T` confirma las políticas. No usamos Nmap ni Nikto para evaluar TLS en esta corrida: estos son **resultados de comprobaciones directas**, no avisos del escáner ni etiquetas nuevas. TLS 1.2 no implica por sí solo una vulnerabilidad.

## Evidencia y reproducción

- [Condiciones verificadas](../data/2026-11-21-nginx-tanda2-condiciones.csv), incluso cuando no hubo afirmación del escáner, y [afirmaciones de Nmap adjudicadas](../data/2026-11-21-nginx-tanda2-nmap.csv), en tablas separadas.
- Cada carpeta de [`r02`](../scans/evidencia/2026-11-21-nginx-tanda2-r02/) guarda comando, stdout, stderr y código de retorno por escenario. La raíz guarda versiones y el certificado **público**. No se copió la clave privada.
- El [primer intento](../scans/evidencia/2026-11-21-nginx-tanda2/) devolvió `403` por permisos restrictivos de la copia del sitio montado. Se corrigieron solo los permisos de esa copia y se repitió la tanda sin modificar el detector, el banner ni las políticas TLS. No se usó ese intento para etiquetar.

En Debian, desde la raíz del repositorio y con el sitio estático legible por Nginx:

```bash
bash scans/adquirir-nginx-tanda2.sh . scans/evidencia/otra-corrida-nginx-tanda2
```

El script levanta ambos proyectos, verifica solo los puertos de loopback asignados y necesita un directorio de evidencia nuevo.
