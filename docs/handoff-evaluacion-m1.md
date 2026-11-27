# Handoff — evaluación de M1 en SOR2 A6-B

**Estado:** las 23 afirmaciones adjudicadas antes de 2026-11-26 son `SUSTENTADO`. Las cuatro tandas nuevas (S28–S44: [métodos HTTP](../results/2026-11-26-metodos-http.md), [ETag](../results/2026-11-26-etag-inodos.md), [soft-404 dinámico](../results/2026-11-26-soft404-dinamico.md) e [identificación](../results/2026-11-26-identificacion-servicios.md)) produjeron los primeros `DESCARTADO`. Esas etiquetas son propuestas y todavía no están en `data/`. La regla para leer cada aviso está en [`verification/reglas-adjudicacion.md`](../verification/reglas-adjudicacion.md), y la [consulta al docente](consulta-profesor-m1.md), reescrita para validarla, queda pendiente de envío.

El parser ya clasifica esos avisos. Cada familia tiene su módulo en [`verification/familias/`](../verification/familias/INTERFAZ.md), con la referencia (`data/2026-11-26-*-referencias.csv`) y la regla B1 correspondiente. La [comparación por familias](../results/comparacion-familias.md) se regenera con `python3 -B -m verification.comparar_familias > results/comparacion-familias.md`. Las cuatro familias se repitieron como r02 en la VM Debian (`2026-11-27-*-r02`): reproducen r01 y agregan dos negativos difíciles. `S45` es un ETag de compilación con tamaño y mtime reales, y `S46` es OpenResty con banner Apache. En las 30 unidades T2, B0 tiene precisión 0,67 (10 FP) y B1 0,87 (3 FP: los banners falsos de S41 y S46 y el ETag de S45), con 3 abstenciones (soft-404 con token y servicio mudo).

Siguientes pasos:

1. Esperar la respuesta del docente sobre la regla y ajustar las etiquetas si hace falta.
2. Implementar M1 con validación por grupos, que deje un grupo afuera por vez. El objetivo es ver si mejora a B1 en las 3 abstenciones y los 3 FP. Las copias a la VM se hacen con `COPYFILE_DISABLE=1 tar --no-xattrs`, para no arrastrar archivos `._*`.

## Cómo retomar

1. Leer la [consigna vigente: Actividades 1–4](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3) y [Actividades 5–7](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=4). La Actividad 1 sugiere pares con y sin la condición; la 7 separa detección de verificación; la 6 pide documentar la insuficiencia de ejemplos sin fabricar resultados. La Actividad 8 pide un [informe reproducible](consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=5).
2. Revisar la evidencia y reproducir los baselines desde la raíz del repo. El [manifiesto](../parser/reportes.csv) identifica los originales incorporados y la [comparación archivada](../results/comparacion-b0-b1.md) fija el alcance actual del comparador: cabeceras, identificación de Nmap y, como ejercicio separado, atribución al frontal. El parser ya incorpora también listado y README, pero el comparador aún no evalúa esas dos familias.

   ```sh
   python3 -B -m parser.normalizar
   python3 -B -m verification.comparar
   python3 -B -m unittest discover -s parser
   python3 -B -m unittest discover -s verification
   ```

3. Para avanzar con la entrega, preparar tablas separadas de **detección por condición** y **verificación por afirmación**. Documentar cobertura, abstenciones, agrupación y controles compartidos con B1. Si se implementa M1 con el objetivo actual, comprobar que entrenamiento y prueba por grupos tengan ambas clases antes de publicar métricas. Si se requiere una evaluación empírica, discutir con el docente el uso de un corpus adicional comparable o la reformulación explícita a detección.

## Qué evidencia hay

| Evidencia | Resultado y alcance |
| --- | --- |
| [Comparación original B0/B1](../results/comparacion-b0-b1.md) | 15 avisos literales de cabeceras y 3 afirmaciones explícitas de producto/versión, sustentados. Doce avisos de cabeceras repiten dos condiciones de fondo. |
| [Listado de directorios, S14–S19](../results/2026-11-27-listado-directorios.md) | 3 avisos sustentados y 3 controles evaluados sin aviso. |
| [Identificación de README, S20–S25](../results/2026-11-27-recursos-publicos.md) | 2 avisos sustentados y 4 controles evaluados sin aviso. Nginx y Apache sirvieron portadas genéricas con `200`; Nikto no las reportó como README. |
| [Acceso público/protegido, S26–S27](../results/2026-11-27-acceso-recursos.md) y [TLS, S09–S10](../results/2026-11-21-nginx-tanda2.md#s09s10-negociación-tls) | Nmap confirmó el desafío Basic en `S27`: es una observación de protección que se mantiene aparte del conjunto actual. Los perfiles TLS se verificaron con OpenSSL; Nmap y Nikto no evaluaron esas versiones en la corrida archivada. |

## Criterios que cambian la interpretación

- **`DESCARTADO`:** existe una afirmación literal y el control independiente y comparable la contradice. Las atribuciones al frontal descartadas en `S12` y `S13` fueron inferencias del ejercicio, no afirmaciones literales de Nmap. Una versión omitida, una condición sin aviso y un `INDETERMINADO` tienen usos distintos.
- **Detección:** registrar ausencia de aviso como resultado solo si se acredita que la comprobación cubrió esa condición. Si no se evaluó, consignarlo aparte.
- **Evaluación:** agrupar variantes de la misma base; los conteos de avisos no equivalen a observaciones independientes. Excluir de las variables lo que revele la referencia o identifique el escenario por diseño.
- **Adquisición:** si se abre otra tanda, elegir primero una afirmación verificable y justificar qué evidencia podría contradecirla. Los pares controlados de Nginx fueron un buen punto de partida; variarlos por sí solo no aporta ejemplos de avisos incorrectos. Para una nueva corrida autorizada, seguir [`AGENTS.md`](../AGENTS.md): conservar comando, stdout, stderr, código de retorno y reporte original por escenario, sin sobrescribir corridas ni guardar credenciales.

## Estado del repositorio al transferirlo

Hay cambios locales y evidencia sin seguimiento de Git. Revisar `git status --short`; un clon remoto por sí solo puede no contener las últimas tandas. En esta sesión se trabajó en español. El [plan de ampliación](plan-ampliacion-dataset.md) conserva el detalle metodológico y el [handoff histórico](handoff.md) documenta las primeras decisiones del laboratorio.
