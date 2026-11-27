# Piloto de identificación de recursos públicos: S20–S25

**Resultado:** dos avisos `SUSTENTADO`, cuatro controles evaluados sin aviso y ningún `DESCARTADO`. Nikto detectó los dos README reales. En Nginx y Apache, una ruta inexistente que devolvió `200` con la portada tampoco produjo aviso.

La [corrida `r02`](../scans/evidencia/2026-11-27-recursos-publicos-r02/) se hizo en Debian con Nikto 2.6.1. El [script](../scans/adquirir-recursos-publicos.sh) cargó una copia literal de la [regla `007302`](../scans/evidencia/2026-11-27-recursos-publicos-r02/regla.stdout.txt) con el plugin nativo `tests`. Los puertos estaban publicados solo en loopback. La regla empieza por `CODE:200`; el motor conservó su comprobación nativa de respuestas que parecen un «no encontrado».

| Escenario | Respuesta de `GET /README.md` y evidencia | JSON de Nikto | Etiqueta |
| --- | --- | --- | --- |
| `S20` · Nginx | [`200`, README del sitio](../scans/evidencia/2026-11-27-recursos-publicos-r02/S20/curl-recurso.cuerpo) · [petición y archivo servido](../scans/evidencia/2026-11-27-recursos-publicos-r02/S20/cobertura.stdout.txt) | [`007302`](../scans/evidencia/2026-11-27-recursos-publicos-r02/S20/nikto.json) | `SUSTENTADO` |
| `S21` · Nginx | [`200`, portada](../scans/evidencia/2026-11-27-recursos-publicos-r02/S21/curl-recurso.cuerpo) · [petición y archivo servido](../scans/evidencia/2026-11-27-recursos-publicos-r02/S21/cobertura.stdout.txt) | [Sin aviso](../scans/evidencia/2026-11-27-recursos-publicos-r02/S21/nikto.json) | — |
| `S22` · Nginx | [`404`](../scans/evidencia/2026-11-27-recursos-publicos-r02/S22/curl-recurso.stdout.txt) · [petición de Nikto](../scans/evidencia/2026-11-27-recursos-publicos-r02/S22/cobertura.stdout.txt) | [Sin aviso](../scans/evidencia/2026-11-27-recursos-publicos-r02/S22/nikto.json) | — |
| `S23` · Apache | [`200`, README del sitio](../scans/evidencia/2026-11-27-recursos-publicos-r02/S23/curl-recurso.cuerpo) · [petición y archivo servido](../scans/evidencia/2026-11-27-recursos-publicos-r02/S23/cobertura.stdout.txt) | [`007302`](../scans/evidencia/2026-11-27-recursos-publicos-r02/S23/nikto.json) | `SUSTENTADO` |
| `S24` · Apache | [`200`, portada](../scans/evidencia/2026-11-27-recursos-publicos-r02/S24/curl-recurso.cuerpo) · [petición y archivo servido](../scans/evidencia/2026-11-27-recursos-publicos-r02/S24/cobertura.stdout.txt) | [Sin aviso](../scans/evidencia/2026-11-27-recursos-publicos-r02/S24/nikto.json) | — |
| `S25` · Apache | [`404`](../scans/evidencia/2026-11-27-recursos-publicos-r02/S25/curl-recurso.stdout.txt) · [petición de Nikto](../scans/evidencia/2026-11-27-recursos-publicos-r02/S25/cobertura.stdout.txt) | [Sin aviso](../scans/evidencia/2026-11-27-recursos-publicos-r02/S25/nikto.json) | — |

En `S20` y `S23`, el texto literal del JSON fue `Readme Found.`. El SHA-256 de cada cuerpo coincide con el del README del contenedor. En `S21` y `S24`, el cuerpo fue idéntico al de `/` y al de una ruta de control `.md` inexistente. Los registros de [Nginx](../scans/evidencia/2026-11-27-recursos-publicos-r02/S21/acceso.stdout.txt) y [Apache](../scans/evidencia/2026-11-27-recursos-publicos-r02/S24/acceso.stdout.txt) muestran que Nikto también consultó otra ruta `.md` inexistente y recibió la misma portada. El resultado es consistente con el filtro de falsos `404` de la comprobación nativa. No se generaliza a todos los fallbacks ni a otras reglas.

- [Dos avisos adjudicados](../data/2026-11-27-recursos-publicos-nikto.csv) y [seis condiciones de detección](../data/2026-11-27-recursos-publicos-condiciones.csv).
- El [primer intento, `r01`](../scans/evidencia/2026-11-27-recursos-publicos-r01/), se conserva. Con `-vhost` y una autoridad que incluía el puerto, Nikto informó `FAIL` y no llegó a consultar el servicio. `r02` usó el mismo valor de cabecera `Host` que el control HTTP sin alterar el destino de conexión. Solo `r02` se incorporó al manifiesto.

El acumulado es **23 afirmaciones literales adjudicadas, todas `SUSTENTADO`**. La tanda amplía la cobertura a otra familia, pero todavía no hay ejemplos refutados para entrenar y evaluar un clasificador de dos clases.
