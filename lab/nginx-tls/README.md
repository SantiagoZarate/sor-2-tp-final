# Escenarios HTTPS

El proyecto Compose `sor2-tls` sirve el mismo sitio y certificado en ambos escenarios.
La única diferencia en Nginx es `ssl_protocols`.

| Servicio | Dirección local | Protocolos |
| --- | --- | --- |
| `s09-tls12-y-13` | `https://localhost:18089` | TLS 1.2 y 1.3 |
| `s10-tls13` | `https://localhost:18090` | TLS 1.3 |

En Debian, con `openssl` instalado, ejecutá desde la raíz del repositorio:

```sh
bash lab/nginx-tls/generar-certificado.sh
```

El certificado público queda en `lab/nginx-tls/certs/localhost.crt`. Es
autofirmado, dura 365 días y tiene `DNS:localhost` como SAN. Usá `localhost`
como nombre del servidor; si necesitás forzar IPv4 con curl, usá
`--resolve localhost:<puerto>:127.0.0.1` sin cambiar el nombre de la URL.
Pasá el certificado explícitamente con `--cacert` (curl) o `-CAfile`
(OpenSSL). No lo agregues al almacén de confianza del sistema.

La clave `lab/nginx-tls/certs/localhost.key` se genera con permisos `0600`.
El directorio `certs/` está excluido de Git. Si ya hay un par completo,
el script lo conserva. Si el directorio existe y el par está incompleto, o si
el certificado venció, mové el directorio fuera del repositorio antes de volver
a ejecutar el script.
