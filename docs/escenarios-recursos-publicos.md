# Tanda de identificación de recursos públicos: S20–S25

Nikto 2.6.1 incluye [`007302`](https://github.com/sullo/nikto/blob/2.6.1/program/databases/db_tests): `GET /README.md`, mensaje literal en el JSON `Readme Found.`. La regla empieza por comprobar el estado `200`; el plugin nativo también intenta reconocer respuestas falsas de «no encontrado». La tanda mantiene esa comprobación y contrasta lo que se sirve realmente con lo que se reporta. Los resultados observados están en el [reporte de la corrida](../results/2026-11-27-recursos-publicos.md).

## Matriz

| Origen | Afirmación y alcance | Grupo | Control independiente y referencia | Evidencia por método |
| --- | --- | --- | --- | --- |
| Nikto `007302`; conservar JSON, `id`, `msg`, `method`, `url` y selector. | Hay un README en `GET /README.md` de la instancia HTTP concreta. | Nginx: `S20`–`S22`. | Comparar la respuesta con `/` y una ruta `.md` inexistente. Cotejar el árbol, la configuración activa y el archivo atendido en el registro. | B0 acepta el aviso. B1 y M1 pueden usar estado, MIME y semejanza entre cuerpos HTTP. El árbol y la resolución interna quedan para la referencia. |
| Mismo aviso nativo y alcance para el segundo sitio. | Misma afirmación, en la instancia de Apache correspondiente. | Apache: `S23`–`S25`. | Mismo control HTTP, con inventario propio, inclusión de `FallbackResource` y archivo atendido en el registro. | Mismas observaciones externas para B1 y M1. La referencia comparte el control HTTP y añade los datos internos. |

- `SUSTENTADO`: Nikto emite `Readme Found`; la respuesta comparable contiene el README público del sitio y el inventario y el registro vinculan ese archivo con la petición.
- `DESCARTADO`: emite `Readme Found`; la petición comparable solo sirve la portada o una página de error, y la configuración, el árbol y la resolución efectiva corroboran que no se sirvió un README.
- `INDETERMINADO`: hay un aviso, pero no se puede vincular al mismo endpoint, petición o respuesta.
- **Sin aviso:** registrar la condición y la cobertura aparte. No se genera una fila de verificación.

Mantener juntos los tres escenarios de cada grupo. Para M1, excluir escenario, puerto, nombres de archivos internos y resultado de la adjudicación. Dos grupos nuevos sirven para comprobar si el comportamiento se repite entre servidores, no para estimar por sí solos la calidad de M1.

## Escenarios de laboratorio

| ID | Grupo | Puerto local | Configuración | Respuesta esperada para `/README.md` |
| --- | --- | ---: | --- | --- |
| `S20` | Nginx | 18100 | README propio y fallback a la portada | `200`, README |
| `S21` | Nginx | 18101 | Sin README, mismo fallback | `200`, portada |
| `S22` | Nginx | 18102 | Sin README ni fallback | `404` |
| `S23` | Apache | 18103 | README propio y fallback a la portada | `200`, README |
| `S24` | Apache | 18104 | Sin README, mismo fallback | `200`, portada |
| `S25` | Apache | 18105 | Sin README ni fallback | `404` |

Cada grupo tiene una portada y un README propios. El fallback es el del sitio, sin reglas por agente de usuario ni excepciones para `/README.md`. La base temporal de Nikto contiene la regla literal `007302`; las comprobaciones internas del plugin quedan activas. El [script de adquisición](../scans/adquirir-recursos-publicos.sh) archiva reportes, cuerpos, cabeceras, configuración e inventario según [la regla de evidencia](../README.md#evidencia).
