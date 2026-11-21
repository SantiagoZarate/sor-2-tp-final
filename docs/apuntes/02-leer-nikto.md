# Cómo leer una salida de Nikto

Nmap identifica qué servicio responde en un puerto. Nikto, en cambio, envía solicitudes HTTP a un servicio web y compara las respuestas con sus comprobaciones. Un aviso es algo que revisar, no una confirmación automática de una vulnerabilidad.

## Ejecutar la primera prueba

El [setup de Debian](../../lab/setup-debian.sh) instala Nikto desde una etiqueta fija. En el Mac se puede instalar con `brew install nikto`; `nikto -Version` muestra información de la versión y de los componentes.

Desde Debian, contra el Nginx de prueba:

```bash
nikto -h http://127.0.0.1:8080 -Plugins headers -nocheck
```

Si usás el [túnel SSH desde el Mac](01-laboratorio-y-nmap.md#por-qué-desde-macos-es-distinto), el destino es `http://127.0.0.1:18080`. `-Plugins headers` selecciona el módulo de cabeceras. `-nocheck` omite la comprobación de actualizaciones al inicio: no actualiza Nikto ni cambia qué comprueba el módulo. Un `git pull` desde `~` no actualiza la instalación, y una copia fijada a una etiqueta no sigue `main`. Para poder comparar resultados, registrar la versión y, si se usó una copia de `main`, también el commit.

## Las partes de la salida

| Parte | Cómo leerla |
| --- | --- |
| Cabecera del escaneo | Versión de Nikto, IP, hostname, puerto y hora de inicio. Describe la ejecución, no los hallazgos. |
| `Platform: Unknown` | Nikto no reconoció un indicio suficiente para clasificar el destino como `Linux/Unix` o `Windows`. No es un error y no describe la máquina desde la que se escanea. |
| `Server: nginx/1.30.7` | Es lo que la respuesta anunció sobre el software. Por sí solo no identifica el sistema operativo ni confirma la versión instalada. |
| `[013587] /: Suggested security header missing: ...` | `013587` identifica la comprobación de Nikto, no es un CVE. `/` es la ruta y el texto indica qué cabecera no vio. Varias cabeceras pueden aparecer bajo el mismo ID. |
| `39 requests: 0 errors and 5 items reported` | En esta ejecución hubo 39 solicitudes, ningún error contabilizado y cinco avisos. Los avisos no equivalen a cinco errores ni a cinco vulnerabilidades confirmadas. |

### ¿De dónde sale `Platform`?

En Nikto 2.6.1, el [perfilador](https://github.com/sullo/nikto/blob/2.6.1/program/plugins/nikto_core.plugin#L1692-L1763) busca [patrones de texto](https://github.com/sullo/nikto/blob/2.6.1/program/databases/db_variables#L61-L62) en cabeceras y cuerpos HTTP. `Server: Microsoft-IIS/10.0` da una pista de Windows y `Server: Apache/2.4.62 (Debian)` de Linux. Un path como `/var/www/html` puede ser una pista para una persona aunque no coincida con los patrones de Nikto.

En el Nginx de prueba, `Platform: Unknown` y `Server: nginx/1.30.7` son compatibles: el banner nombra un servidor web que puede correr en distintos sistemas. Para verificar la distribución del contenedor de forma independiente, desde Debian se puede consultar `docker exec nginx-prueba cat /etc/os-release`. Eso describe el espacio de usuario del contenedor, no el sistema de la VM ni el del Mac.
