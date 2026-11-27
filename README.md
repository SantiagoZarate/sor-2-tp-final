# TP Final SOR2 — A6-B

Verificación inteligente de hallazgos de pentesting mediante correlación de evidencias y Machine Learning.

## Objetivo

Construir un laboratorio controlado, recopilar y normalizar hallazgos de Nmap y Nikto, verificarlos con evidencia independiente y comparar la aceptación directa de los reportes (B0), las reglas técnicas (B1) y un clasificador supervisado (M1).

Las etiquetas de referencia son **SUSTENTADO**, **DESCARTADO** e **INDETERMINADO**. El objetivo no es predecir la criticidad CVSS.

## Estado

La Fase 1 cuenta con un [catálogo de seis escenarios Nginx](docs/escenarios-nginx.md) reproducibles con Docker Compose, una [primera auditoría HTTP propia](results/2026-11-21-cabeceras.md) y una [corrida de Nikto limitada a la comprobación de cabeceras en `GET /`](results/2026-11-21-nikto-cabeceras.md). La normalización y la comparación B0/B1 ya se reproducen con los reportes archivados. Los pilotos de [listado de directorios](results/2026-11-27-listado-directorios.md) e [identificación de recursos públicos](results/2026-11-27-recursos-publicos.md) aportaron cinco avisos sustentados. El [plan de ampliación](docs/plan-ampliacion-dataset.md) sigue abierto: aún faltan avisos refutados para evaluar M1.

Las pruebas manuales y los conceptos que vamos aprendiendo están en las [notas de laboratorio](docs/apuntes/00-index.md).

La [segunda tanda de escenarios](docs/escenarios-nginx-segunda-tanda.md) ya se ejecutó en Debian: el [reporte de `S07`–`S10`](results/2026-11-21-nginx-tanda2.md) incluye el XML de Nmap para identificación de servicio y las comprobaciones directas de TLS.

Los [escenarios `S11`–`S12`](docs/escenarios-http-con-proxy.md) comparan el acceso directo al mismo Apache y el acceso a través de Nginx. El [reporte de atribución](results/2026-11-21-http-con-proxy.md) documenta un `DESCARTADO` al evaluar la interpretación de B0 sobre el componente frontal.

El [escenario `S13`](docs/escenario-s13-evidencia-limitada.md) separa la revisión externa del inventario: la misma atribución fue `INDETERMINADO` con evidencia limitada y `DESCARTADO` como referencia final.

## Estructura

| Directorio | Contenido |
| --- | --- |
| `docs/` | Consignas, notas, referencias y decisiones de trabajo. |
| `lab/` | Servicios, configuraciones y escenarios reproducibles. |
| `scans/` | Scripts de adquisición y reportes originales. |
| `parser/` | Normalización, esquema de datos y pruebas. |
| `verification/` | Verificaciones independientes, reglas y evidencias. |
| `ml/` | Variables, entrenamiento y evaluación. |
| `data/` | Casos normalizados y etiquetas de referencia. |
| `results/` | Decisiones de B0/B1/M1, métricas y gráficos. |
| `reports/` | Informes generados automáticamente. |
| `informe/` | Informe académico final. |

## Instalación, ejecución y reproducción

### Preparar la VM Debian

Desde la raíz del repositorio, con un usuario que tenga acceso a `sudo`:

```sh
bash lab/setup-debian.sh
exec zsh
```

El script instala Zsh con autocompletado por Tab, sugerencias del historial y resaltado de sintaxis, además de Nmap, Nikto, tmux y `batcat`. Instala Nikto desde una versión fija de su repositorio oficial y crea el enlace `~/.local/bin/bat` a `batcat`.

Para usar Zsh también en futuros inicios de sesión, ejecutá `chsh -s /usr/bin/zsh` y volvé a iniciar sesión.

### Normalizar y comparar los reportes archivados

Desde la raíz del repositorio, con Python 3.10+ y sin levantar la VM:

```sh
python3 -B -m parser.normalizar
python3 -B -m verification.comparar
python3 -B -m unittest discover -s parser -v
python3 -B -m unittest discover -s verification -v
```

El [esquema del parser](parser/README.md) describe la salida JSONL y cómo rastrear cada observación. La [tabla B0/B1](results/comparacion-b0-b1.md) separa las decisiones, las referencias y los controles sin aviso. M1 sigue pendiente.

## Alcance y cuidados metodológicos

- Utilizar únicamente sistemas controlados y autorizados del laboratorio.
- Conservar la procedencia de los hallazgos y la evidencia de verificación independiente.
- No tratar automáticamente los casos indeterminados como negativos.
- Separar entrenamiento y prueba por escenarios o configuraciones independientes.
- Evitar filtraciones de información desde las etiquetas de referencia hacia las variables predictivas.
- No versionar credenciales ni información sensible.

## Consigna

La consigna extendida se encuentra en [`docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf`](docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf).
