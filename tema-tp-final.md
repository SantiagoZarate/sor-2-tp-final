# Tema elegido para el TP Final de SOR2

## A6 — Clasificación de Vulnerabilidades de Pentest con ML

- **Materia:** SOR2 — UNGS 2026.
- **Nivel del catálogo:** Intermedio-Avanzado.
- **Conexión con trabajos anteriores:** TP Pentest: reconocimiento, Nmap y clasificación manual de hallazgos con CVSS.
- **Herramientas del catálogo:** Nmap, Nikto, OpenVAS, Python, scikit-learn y NVD API.

## Problema del catálogo

¿Puede un modelo de ML clasificar automáticamente la criticidad de hallazgos de Nmap y Nikto (CRÍTICO/ALTO/MEDIO/BAJO) con precisión suficiente para asistir o reemplazar la clasificación manual?

## Motivación

Realizar un trabajo de alcance manejable y construir un prototipo útil para el portfolio, orientado a una búsqueda laboral en roles de AI Engineer o Forward Deployed Engineer (FDE).

## Alcance inicial propuesto

Pendiente de aprobación del docente:

- Comenzar con un único escáner.
- Normalizar los hallazgos.
- Entrenar y evaluar un modelo de clasificación de criticidad.
- Incorporar una interfaz sencilla para visualizar los resultados.

## Datos y etiquetas: interpretación pendiente de confirmar

La NVD API podría utilizarse como fuente de CVE y puntajes CVSS para construir las etiquetas de severidad.

Si las etiquetas se derivan del puntaje CVSS, el modelo no debería recibir ese puntaje ni campos equivalentes que revelen directamente la respuesta.

No todos los hallazgos de un escáner tienen un CVE asociado. Es necesario aclarar si se espera entrenar con descripciones de CVE y aplicar el modelo a hallazgos, o construir primero un dataset de hallazgos vinculados con CVE.

## Próximos pasos

1. Confirmar con el docente la disponibilidad del tema y solicitar las consignas específicas.
2. Acordar el enfoque de datos, etiquetas y evaluación.
3. Validar el alcance de un único escáner.
4. Preparar la propuesta de una página solicitada por el catálogo.
