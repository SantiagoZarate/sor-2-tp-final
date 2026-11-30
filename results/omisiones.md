# Omisiones del escáner: detección frente a condiciones sembradas

Generado con `python3 -B -m verification.omisiones`. Inventario: [condiciones-sembradas.csv](../data/condiciones-sembradas.csv). Responde al punto de la Actividad 7 que pide «considerar también problemas presentes no reportados por el escáner».

## Por qué hace falta

Las comparaciones de [`comparacion-familias.md`](comparacion-familias.md) y [`comparacion-m1.md`](comparacion-m1.md) parten de los **avisos**: B0, B1 y M1 deciden sobre lo que el escáner reportó. Si el escáner calla ante un problema real, ese caso no llega a ninguna tabla, y un recall de 1,00 solo significa que no se perdió nada *de lo reportado*. Para medir el pipeline completo (escáner + verificación) hay que partir de las **condiciones sembradas** en el laboratorio y ver cuáles reportó el escáner.

Son dos etapas distintas:

- **Detección** (escáner): ¿avisó de la condición? Una omisión es un problema presente sin aviso (FN de detección). Un aviso sobre una condición ausente es un FP de detección.
- **Verificación** (B0, B1, M1): sobre lo que se avisó, ¿se confirma o se refuta? Sus errores están en las matrices de las comparaciones.

Las métricas de ambas etapas tienen unidades distintas. Para medir el recall de punta a punta habría que seguir las mismas condiciones sembradas hasta la decisión final de verificación.

## Cómo se mide

- **Unidad:** escenario × condición sembrada. Las réplicas (`r01` en macOS, `r02` en Debian) no suman casos: el script exige que todas las corridas del escenario coincidan en si hubo aviso.
- **«Presente»** sale del diseño del escenario y de su evidencia (control activo, árbol, `stat`, cabeceras), anotada en el inventario.
- **«Reportado»** se calcula: en cabeceras, listado y recursos, si el reporte normalizado tiene el ID de Nikto de la condición en ese escenario; en S28–S48, si la familia tiene alguna afirmación T2 del escenario. En las familias, además, se comprueba que la referencia coincida con el inventario (un escenario con la condición presente debe tener un T2 `SUSTENTADO`; uno sin ella, ninguno).
- **Granularidad:** un escenario con la condición presente cuenta como detectado aunque también reciba avisos falsos (S38 tiene sus dos recursos reales y cientos de rutas soft-404). Esos avisos falsos se miden en la verificación, no aquí.
- **Universo:** condiciones que el escáner evaluó y cuya presencia se conoce. Las demás se listan aparte y no entran en las cifras.

## Matriz de detección

Filas: condición sembrada. Columnas: qué hizo el escáner. «Recall de detección» = detectados / presentes; «precisión de detección» = detectados / reportados.

| Tanda | Escenarios | Presente y reportado (VP) | Presente sin aviso (FN, omisión) | Ausente y reportado (FP) | Ausente sin aviso (VN) | Recall de detección | Precisión de detección |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cabeceras HTTP | 6 | 3 | 0 | 0 | 3 | 1.00 | 1.00 |
| Listado de directorios | 6 | 3 | 0 | 0 | 3 | 1.00 | 1.00 |
| Recursos públicos | 6 | 2 | 0 | 0 | 4 | 1.00 | 1.00 |
| Métodos HTTP | 5 | 2 | 0 | 3 | 0 | 1.00 | 0.40 |
| ETag con inodo | 5 | 2 | 0 | 2 | 1 | 1.00 | 0.50 |
| Recursos reportados (soft-404 dinámico) | 4 | 2 | 0 | 1 | 1 | 1.00 | 0.67 |
| **Total** | 32 | 14 | 0 | 6 | 12 | 1.00 | 0.70 |

## Lectura

- **Ninguna omisión en el universo evaluado.** El escáner avisó de las 14 condiciones presentes. Los falsos negativos de verificación corresponden a hallazgos ya reportados y no equivalen a omisiones de detección.
- **Falsos positivos de detección:** en 6 unidades escenario × condición se reportó una condición ausente. Los falsos positivos de B0 se cuentan por mecanismo × escenario y pueden tener otro total.
- **Es un resultado del diseño, no un mérito del escáner.** Cada condición se sembró donde Nikto mira: en `GET /`, en rutas de su base (`/docs/`, `/README.md`, `/data/readme.txt`) o en el `Allow` de `OPTIONS /`. El laboratorio se construyó para tener avisos refutables (FP de detección), no problemas escondidos. Un recall de detección de 1,00 vale solo dentro de ese universo; un problema fuera de la cobertura del escáner (escritura habilitada solo en un subdirectorio, un listado en una ruta que Nikto no prueba) sería una omisión que este laboratorio no mide.

## Por escenario

| Tanda | Escenario | Condición | Presente | Detección | Corridas | Evidencia |
| --- | --- | --- | --- | --- | --- | --- |
| Cabeceras HTTP | S01 | falta X-Content-Type-Options en GET / | si | VP (detectado) | `2026-11-21-nikto-cabeceras-r03` | [curl.stdout.txt](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S01/curl.stdout.txt) |
| Cabeceras HTTP | S02 | falta X-Content-Type-Options en GET / | no | VN (silencio correcto) | `2026-11-21-nikto-cabeceras-r03` | [curl.stdout.txt](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S02/curl.stdout.txt) |
| Cabeceras HTTP | S03 | falta Referrer-Policy en GET / | si | VP (detectado) | `2026-11-21-nikto-cabeceras-r03` | [curl.stdout.txt](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S03/curl.stdout.txt) |
| Cabeceras HTTP | S04 | falta Referrer-Policy en GET / | no | VN (silencio correcto) | `2026-11-21-nikto-cabeceras-r03` | [curl.stdout.txt](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S04/curl.stdout.txt) |
| Cabeceras HTTP | S05 | falta Content-Security-Policy en GET / | si | VP (detectado) | `2026-11-21-nikto-cabeceras-r03` | [curl.stdout.txt](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S05/curl.stdout.txt) |
| Cabeceras HTTP | S06 | falta Content-Security-Policy en GET / | no | VN (silencio correcto) | `2026-11-21-nikto-cabeceras-r03` | [curl.stdout.txt](../scans/evidencia/2026-11-21-nikto-cabeceras-r03/S06/curl.stdout.txt) |
| Perfil TLS | S09 | acepta TLS 1.2 | si | No evaluada | — | [tls1_2.stderr.txt](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S09/tls1_2.stderr.txt) |
| Perfil TLS | S10 | acepta TLS 1.2 | no | No evaluada | — | [tls1_2.stderr.txt](../scans/evidencia/2026-11-21-nginx-tanda2-r02/S10/tls1_2.stderr.txt) |
| Listado de directorios | S14 | lista el directorio /docs/ | si | VP (detectado) | `2026-11-27-listado-directorios-r02` | [curl.cuerpo.html](../scans/evidencia/2026-11-27-listado-directorios-r02/S14/curl.cuerpo.html) |
| Listado de directorios | S15 | lista el directorio /docs/ | no | VN (silencio correcto) | `2026-11-27-listado-directorios-r02` | [curl.cuerpo.html](../scans/evidencia/2026-11-27-listado-directorios-r02/S15/curl.cuerpo.html) |
| Listado de directorios | S16 | lista el directorio /docs/ | si | VP (detectado) | `2026-11-27-listado-directorios-r02` | [curl.cuerpo.html](../scans/evidencia/2026-11-27-listado-directorios-r02/S16/curl.cuerpo.html) |
| Listado de directorios | S17 | lista el directorio /docs/ | no | VN (silencio correcto) | `2026-11-27-listado-directorios-r02` | [curl.cuerpo.html](../scans/evidencia/2026-11-27-listado-directorios-r02/S17/curl.cuerpo.html) |
| Listado de directorios | S18 | lista el directorio /docs/ | si | VP (detectado) | `2026-11-27-listado-directorios-r02` | [curl.cuerpo.html](../scans/evidencia/2026-11-27-listado-directorios-r02/S18/curl.cuerpo.html) |
| Listado de directorios | S19 | lista el directorio /docs/ | no | VN (silencio correcto) | `2026-11-27-listado-directorios-r02` | [curl.cuerpo.html](../scans/evidencia/2026-11-27-listado-directorios-r02/S19/curl.cuerpo.html) |
| Recursos públicos | S20 | sirve un README real en /README.md | si | VP (detectado) | `2026-11-27-recursos-publicos-r02` | [curl-recurso.cuerpo](../scans/evidencia/2026-11-27-recursos-publicos-r02/S20/curl-recurso.cuerpo) |
| Recursos públicos | S21 | sirve un README real en /README.md | no | VN (silencio correcto) | `2026-11-27-recursos-publicos-r02` | [curl-recurso.cuerpo](../scans/evidencia/2026-11-27-recursos-publicos-r02/S21/curl-recurso.cuerpo) |
| Recursos públicos | S22 | sirve un README real en /README.md | no | VN (silencio correcto) | `2026-11-27-recursos-publicos-r02` | [curl-recurso.cuerpo](../scans/evidencia/2026-11-27-recursos-publicos-r02/S22/curl-recurso.cuerpo) |
| Recursos públicos | S23 | sirve un README real en /README.md | si | VP (detectado) | `2026-11-27-recursos-publicos-r02` | [curl-recurso.cuerpo](../scans/evidencia/2026-11-27-recursos-publicos-r02/S23/curl-recurso.cuerpo) |
| Recursos públicos | S24 | sirve un README real en /README.md | no | VN (silencio correcto) | `2026-11-27-recursos-publicos-r02` | [curl-recurso.cuerpo](../scans/evidencia/2026-11-27-recursos-publicos-r02/S24/curl-recurso.cuerpo) |
| Recursos públicos | S25 | sirve un README real en /README.md | no | VN (silencio correcto) | `2026-11-27-recursos-publicos-r02` | [curl-recurso.cuerpo](../scans/evidencia/2026-11-27-recursos-publicos-r02/S25/curl-recurso.cuerpo) |
| Acceso a recursos | S26 | /README.md accesible sin autenticación | si | No evaluada | — | [curl-anonimo.stdout.txt](../scans/evidencia/2026-11-27-acceso-recursos-r01/S26/curl-anonimo.stdout.txt) |
| Acceso a recursos | S27 | /README.md accesible sin autenticación | no | No evaluada | — | [curl-anonimo.stdout.txt](../scans/evidencia/2026-11-27-acceso-recursos-r01/S27/curl-anonimo.stdout.txt) |
| Métodos HTTP | S28 | PUT y DELETE escriben sin credenciales | si | VP (detectado) | `2026-11-26-metodos-http-r01`, `2026-11-27-metodos-http-r02` | [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r02/S28/control-put.stdout.txt) |
| Métodos HTTP | S29 | PUT y DELETE escriben sin credenciales | no | FP (aviso falso) | `2026-11-26-metodos-http-r01`, `2026-11-27-metodos-http-r02` | [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r02/S29/control-put.stdout.txt) |
| Métodos HTTP | S30 | PUT y DELETE escriben sin credenciales | si | VP (detectado) | `2026-11-26-metodos-http-r01`, `2026-11-27-metodos-http-r02` | [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r02/S30/control-put.stdout.txt) |
| Métodos HTTP | S31 | PUT y DELETE escriben sin credenciales | no | FP (aviso falso) | `2026-11-26-metodos-http-r01`, `2026-11-27-metodos-http-r02` | [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r02/S31/control-put.stdout.txt) |
| Métodos HTTP | S47 | PUT y DELETE escriben sin credenciales | desconocido | Reportado; presencia desconocida | `2026-11-27-metodos-http-r03` | [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S47/control-put.stdout.txt) |
| Métodos HTTP | S48 | PUT y DELETE escriben sin credenciales | no | FP (aviso falso) | `2026-11-27-metodos-http-r03` | [control-put.stdout.txt](../scans/evidencia/2026-11-27-metodos-http-r03/S48/control-put.stdout.txt) |
| ETag con inodo | S32 | el ETag de / contiene el inodo del archivo | si | VP (detectado) | `2026-11-26-etag-inodos-r01`, `2026-11-27-etag-inodos-r02` | [curl-raiz.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S32/curl-raiz.stdout.txt) · [stat-antes.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S32/stat-antes.stdout.txt) |
| ETag con inodo | S33 | el ETag de / contiene el inodo del archivo | no | VN (silencio correcto) | `2026-11-26-etag-inodos-r01`, `2026-11-27-etag-inodos-r02` | [curl-raiz.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S33/curl-raiz.stdout.txt) · [stat-antes.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S33/stat-antes.stdout.txt) |
| ETag con inodo | S34 | el ETag de / contiene el inodo del archivo | no | FP (aviso falso) | `2026-11-26-etag-inodos-r01`, `2026-11-27-etag-inodos-r02` | [curl-raiz.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S34/curl-raiz.stdout.txt) · [stat-antes.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S34/stat-antes.stdout.txt) |
| ETag con inodo | S35 | el ETag de / contiene el inodo del archivo | si | VP (detectado) | `2026-11-26-etag-inodos-r01`, `2026-11-27-etag-inodos-r02` | [curl-raiz.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S35/curl-raiz.stdout.txt) · [stat-antes.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S35/stat-antes.stdout.txt) |
| ETag con inodo | S45 | el ETag de / contiene el inodo del archivo | no | FP (aviso falso) | `2026-11-27-etag-inodos-r02` | [curl-raiz.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S45/curl-raiz.stdout.txt) · [stat-antes.stdout.txt](../scans/evidencia/2026-11-27-etag-inodos-r02/S45/stat-antes.stdout.txt) |
| Recursos reportados (soft-404 dinámico) | S36 | existen recursos reales además de la portada | no | FP (aviso falso) | `2026-11-26-soft404-dinamico-r01`, `2026-11-27-soft404-dinamico-r02` | [arbol.stdout.txt](../scans/evidencia/2026-11-27-soft404-dinamico-r02/S36/arbol.stdout.txt) |
| Recursos reportados (soft-404 dinámico) | S37 | existen recursos reales además de la portada | no | VN (silencio correcto) | `2026-11-26-soft404-dinamico-r01`, `2026-11-27-soft404-dinamico-r02` | [arbol.stdout.txt](../scans/evidencia/2026-11-27-soft404-dinamico-r02/S37/arbol.stdout.txt) |
| Recursos reportados (soft-404 dinámico) | S38 | existen recursos reales además de la portada | si | VP (detectado) | `2026-11-26-soft404-dinamico-r01`, `2026-11-27-soft404-dinamico-r02` | [arbol.stdout.txt](../scans/evidencia/2026-11-27-soft404-dinamico-r02/S38/arbol.stdout.txt) |
| Recursos reportados (soft-404 dinámico) | S39 | existen recursos reales además de la portada | si | VP (detectado) | `2026-11-26-soft404-dinamico-r01`, `2026-11-27-soft404-dinamico-r02` | [arbol.stdout.txt](../scans/evidencia/2026-11-27-soft404-dinamico-r02/S39/arbol.stdout.txt) |

## Fuera del universo

No entran en las cifras porque el escáner no evaluó la condición o porque su presencia no se conoce:

- **S09** (acepta TLS 1.2): Nikto y Nmap no evaluaron versiones de TLS en esta tanda; la condición solo se comprobó con OpenSSL.
- **S10** (acepta TLS 1.2): Nikto y Nmap no evaluaron versiones de TLS en esta tanda; la condición solo se comprobó con OpenSSL.
- **S26** (/README.md accesible sin autenticación): El script http-auth de Nmap solo informa desafíos de autenticación; no evalúa la exposición del documento.
- **S27** (/README.md accesible sin autenticación): El script http-auth de Nmap solo informa desafíos de autenticación; no evalúa la exposición del documento.
- **S47** (PUT y DELETE escriben sin credenciales): Sin credenciales responde 401; con credenciales podría escribir y los controles nunca se autentican (R7). Corrida reservada.
- **Identificación de servicios (S07, S08, S40–S46) y atribución al frontal (S11–S13):** no son problemas presentes o ausentes sino afirmaciones sobre la identidad del servicio. Que Nmap no muestre la versión en S08 es lo correcto, porque el servidor la oculta (`server_tokens off`): no hay nada que omitir. Los errores de identidad (banners falsos en S41 y S46) ya son `DESCARTADO` en las comparaciones.

