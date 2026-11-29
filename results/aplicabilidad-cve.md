# Aplicabilidad de los CVE asociados a los hallazgos

Generado por `python3 -B -m verification.aplicabilidad_cve`. CVSS: puntuación principal de la API 2.0 del NVD (`data/nvd/`).

- Filas (hallazgo × CVE × corrida): 564
- CVE distintos: 23
- Unidades: 9

## Por unidad

| Unidad | Fuente | CVE | CVSS | Avisos | Etiqueta | Aplicabilidad |
| --- | --- | --- | --- | ---: | --- | --- |
| S32·etag-3-campos | Nikto (references) | CVE-2003-1418 | 4.3 (MEDIUM, v2.0) | 1 | SUSTENTADO | La condición (inodo en el ETag) está presente, pero el producto y la versión no son los del CVE. |
| S34·etag-3-campos | Nikto (references) | CVE-2003-1418 | 4.3 (MEDIUM, v2.0) | 1 | DESCARTADO | No aplica: el hallazgo en el que se apoya es falso. |
| S35·etag-3-campos | Nikto (references) | CVE-2003-1418 | 4.3 (MEDIUM, v2.0) | 1 | SUSTENTADO | La condición (inodo en el ETag) está presente, pero el producto y la versión no son los del CVE. |
| S36·reserva-con-token | Nikto (references) | 21 CVE | 5.0–7.5 | 137 | DESCARTADO | No aplica: el hallazgo en el que se apoya es falso. |
| S38·reserva-con-token | Nikto (references) | 21 CVE | 5.0–7.5 | 137 | DESCARTADO | No aplica: el hallazgo en el que se apoya es falso. |
| S40·banner | Nmap -sV (correlación manual) | CVE-2021-41773 | 9.8 (CRITICAL, v3.1) | 1 | SUSTENTADO | Producto y versión afectados. La condición de configuración no se verificó. |
| S41·banner | Nmap -sV (correlación manual) | CVE-2021-41773 | 9.8 (CRITICAL, v3.1) | 1 | DESCARTADO | No aplica: el hallazgo en el que se apoya es falso. |
| S45·etag-3-campos | Nikto (references) | CVE-2003-1418 | 4.3 (MEDIUM, v2.0) | 1 | DESCARTADO | No aplica: el hallazgo en el que se apoya es falso. |
| S46·banner | Nmap -sV (correlación manual) | CVE-2021-41773 | 9.8 (CRITICAL, v3.1) | 1 | DESCARTADO | No aplica: el hallazgo en el que se apoya es falso. |

## CVE

| CVE | CVSS | Unidades | Nota |
| --- | --- | --- | --- |
| CVE-1999-0738 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-1999-0739 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-1999-0930 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-1999-1451 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-1999-1520 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2001-0821 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2001-1013 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-0579 | 7.5 (HIGH, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-0614 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-0943 | 6.4 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-1264 | 7.5 (HIGH, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-1432 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-1717 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-2057 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-2058 | 7.5 (HIGH, v3.1) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2002-2342 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2003-1418 | 4.3 (MEDIUM, v2.0) | S32·etag-3-campos, S34·etag-3-campos, S35·etag-3-campos, S45·etag-3-campos | El CVE describe Apache 1.3.22–1.3.27 sobre OpenBSD. Nikto lo cita para cualquier ETag de tres campos, sin mirar producto ni versión. |
| CVE-2004-1873 | 7.5 (HIGH, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2004-2104 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2004-2106 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2005-0595 | 7.5 (HIGH, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2006-2948 | 5.0 (MEDIUM, v2.0) | S36·reserva-con-token, S38·reserva-con-token |  |
| CVE-2021-41773 | 9.8 (CRITICAL, v3.1) | S40·banner, S41·banner, S46·banner | Afecta a Apache HTTP Server 2.4.49. Para leer archivos fuera del docroot hace falta además que esos directorios no estén protegidos con `Require all denied`. |
