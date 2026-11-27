# Normalización de reportes archivados

Desde la raíz del repositorio, con Python 3.10+ y sin dependencias externas:

```sh
python3 -B -m parser.normalizar --escenario S08
python3 -B -m parser.normalizar --escenario S01
python3 -B -m parser.normalizar
python3 -B -m unittest discover -s parser -v
```

La salida es JSON Lines, una observación por línea. Los dos primeros comandos permiten inspeccionar un ejemplo de cada formato. [`reportes.csv`](reportes.csv) fija los originales incluidos y su orden: los seis JSON de cabeceras de Nikto, cinco XML de Nmap, los seis JSON de cada piloto (listado de directorios e identificación de recursos públicos) y los reportes de las tandas S28–S44 (métodos HTTP, ETag, soft-404 dinámico e identificación de servicios). La columna opcional `campos_nmap` indica qué atributos de `service` se tratan como afirmaciones; si está vacía, solo `product` y `version`. En S40–S44 incluye también `name`, para evaluar el nombre deducido de la tabla de puertos (`method="table"`). No selecciona intentos fallidos ni recorre directorios buscando reportes. No se abre ninguna conexión.

## Esquema

| Campo | Contenido |
| --- | --- |
| `corrida`, `escenario`, `herramienta` | Identidad y procedencia, declaradas en el manifiesto. |
| `activo`, `servicio`, `puerto`, `transporte`, `fecha_utc` | Contexto si está disponible. En Nikto, `servicio: http` viene del alcance `http://…/` documentado de la corrida (se marca `origen_servicio: manifiesto`), no del JSON. |
| `categoria`, `tipo_observacion` | Clasificación local por ID nativo (tabla `AVISOS_NIKTO` en [`normalizar.py`](normalizar.py)): identificación de servicio, producto o versión, ausencia de cabecera, listado (`003012`), README (`007302`), ETag (`999984`), métodos anunciados o probados (`999990`, `400000`–`400002`, `999977`, `999995`/`999994`, `000434`), versión obsoleta (`600050`) u otro aviso sin clasificar. Qué se adjudica de cada uno lo fija [`reglas-adjudicacion.md`](../verification/reglas-adjudicacion.md). |
| `id_nikto` | ID del aviso como cadena de seis dígitos; el JSON nativo puede traerlo como número. |
| `afirmacion` | Par `campo`/`valor` exacto del XML o JSON. |
| `evidencia` | Campos nativos que sustentan la observación del escáner, no la verificación independiente. En Nikto conserva, si existen, ID, método, ruta y referencias del aviso. |
| `cabecera` | Nombre normalizado de la cabecera si el texto coincide con el patrón de la comprobación adaptada. |
| `reporte`, `ubicacion` | Ruta relativa a la raíz y selector exacto: XPath de Nmap (desde 1) o JSON Pointer de Nikto (desde 0). El par identifica una observación dentro de este conjunto. |

Los campos faltantes o nulos se omiten; una cadena vacía que conste en la evidencia nativa no equivale a un negativo. Nmap aporta solo afirmaciones explícitas de producto o versión: `name`, estado de puerto, atributos de servicio y CPE dan contexto, sin producir avisos ni CVE. En S08 hay una observación de producto, no una observación negativa de versión. Nikto aporta una fila por aviso nativo, sin interpretar su aplicabilidad. Un objetivo con arreglo de avisos vacío no genera filas.

## Comparación y duplicados

- El ID de Nikto no identifica unívocamente un aviso: `013587` se usa para varias cabeceras. Para cotejar referencias se considera corrida, escenario, puerto, ID, método, ruta y cabecera. Un puerto compartido o un ID idéntico no bastan para fusionar observaciones. Para Nmap se distingue el campo y se coteja también el reporte y su valor.
- Se mantienen todos los avisos y sus localizadores; la comparación muestra por separado los contrastes y las repeticiones de fondo. Los pares de configuraciones y la familia de proxy no se tratan como observaciones independientes para evaluar un modelo.
- Las condiciones verificadas sin aviso y las atribuciones derivadas al frontal no son observaciones del parser. La [comparación B0/B1](../results/comparacion-b0-b1.md) las mantiene separadas de las afirmaciones literales del escáner.
