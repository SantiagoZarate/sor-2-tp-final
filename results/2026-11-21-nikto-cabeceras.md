# Nikto: verificación de cabeceras en S01–S06

**Resultado:** 15 avisos de ausencia `SUSTENTADO`, 0 `DESCARTADO` y 0 `INDETERMINADO`. Tres corresponden a las cabeceras que variamos; los otros 12 repiten dos ausencias comunes a todos los escenarios. No son 15 ejemplos independientes.

| Escenario | Cabecera del contraste | Resultado para esa cabecera | Avisos de fondo |
| --- | --- | --- | ---: |
| [S01](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S01/) | `X-Content-Type-Options` | `SUSTENTADO`: ausente | 2 |
| [S02](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S02/) | `X-Content-Type-Options` | Presente; sin aviso de esa cabecera | 2 |
| [S03](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S03/) | `Referrer-Policy` | `SUSTENTADO`: ausente | 2 |
| [S04](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S04/) | `Referrer-Policy` | Presente; sin aviso de esa cabecera | 2 |
| [S05](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S05/) | `Content-Security-Policy` | `SUSTENTADO`: ausente | 2 |
| [S06](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S06/) | `Content-Security-Policy` | Presente; sin aviso de esa cabecera | 2 |

Los dos avisos de fondo de cada escenario fueron `Permissions-Policy` y `Strict-Transport-Security` ausentes. `curl` devolvió `HTTP/1.1 200 OK` en los seis escenarios, sin las cabeceras reportadas; `nginx -T` concuerda. La etiqueta confirma **la ausencia en `GET /`**, no la relevancia de una mitigación ni una vulnerabilidad explotable. HSTS no aplica al acceso de esta corrida (HTTP a una IP); eso no refuta la ausencia. Los controles sin aviso para la cabecera del contraste no llevan etiqueta de hallazgo.

## Adquisición y trazabilidad

Se ejecutó el 21 de noviembre de 2026 UTC desde la VM Debian, apuntando solo a `127.0.0.1:18081–18086`. Se usó Nikto 2.6.1 con una [adaptación de solo lectura de la comprobación `013587`](../scans/nikto_sor2_cabeceras.plugin), no el plugin `headers` completo. Nikto hizo tres solicitudes HTTP por escenario (`GET /` de conexión, inicialización y verificación), sin errores. La plataforma se fijó en `nix`, no fue una inferencia del escáner.

- [Corrida válida (r03)](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/): cada carpeta `S01`–`S06` guarda el comando exacto, stdout, stderr, código de retorno y `nikto.json` original, además de `curl`, `nginx -T` y el puerto publicado. En `nginx.stderr.txt` pueden aparecer mensajes normales de validación.
- [Tabla de avisos etiquetados](../data/2026-11-21-nikto-cabeceras.csv): una fila por aviso. Mantenerla separada de la corrida de la [auditoría HTTP propia](2026-11-21-cabeceras.md).
- Intentos [r01](../scans/evidencia/2026-11-21-nikto-cabeceras/) y [r02](../scans/evidencia/2026-11-21-nikto-cabeceras-r02/) conservados para depuración: el primero tuvo una opción no aceptada por el ejecutable y el segundo abortó por un error de integración. No aportan hallazgos.

Para repetir la adquisición desde el repo en Debian, con los seis contenedores levantados:

```bash
bash scans/adquirir-cabeceras-nikto.sh lab/nginx-escenarios scans/evidencia/otra-corrida-nikto
```

El directorio de salida debe ser nuevo. Para entrenar, hace falta incorporar hallazgos verificables de más de una clase y mantener separados los escenarios de entrenamiento y prueba.
