# TP Final SOR2 — A6-B

Verificación inteligente de hallazgos de pentesting mediante correlación de evidencias y Machine Learning.

## Objetivo

Construir un laboratorio controlado, recopilar y normalizar hallazgos de Nmap y Nikto, verificarlos con evidencia independiente y comparar la aceptación directa de los reportes (B0), las reglas técnicas (B1) y un clasificador supervisado (M1).

Las etiquetas de referencia son **SUSTENTADO**, **DESCARTADO** e **INDETERMINADO**. El objetivo no es predecir la criticidad CVSS.

## Estado

La Fase 1 cuenta con un [catálogo de seis escenarios Nginx](docs/escenarios-nginx.md) reproducibles con Docker Compose, una [primera auditoría HTTP propia](results/2026-11-21-cabeceras.md) y una [corrida de Nikto limitada a la comprobación de cabeceras en `GET /`](results/2026-11-21-nikto-cabeceras.md). El pipeline completo de adquisición, normalización y ML todavía no está implementado.

Las pruebas manuales y los conceptos que vamos aprendiendo están en las [notas de laboratorio](docs/apuntes/00-index.md).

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

## Alcance y cuidados metodológicos

- Utilizar únicamente sistemas controlados y autorizados del laboratorio.
- Conservar la procedencia de los hallazgos y la evidencia de verificación independiente.
- No tratar automáticamente los casos indeterminados como negativos.
- Separar entrenamiento y prueba por escenarios o configuraciones independientes.
- Evitar filtraciones de información desde las etiquetas de referencia hacia las variables predictivas.
- No versionar credenciales ni información sensible.

## Consigna

La consigna extendida se encuentra en [`docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf`](docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf).
