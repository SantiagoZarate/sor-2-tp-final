# 3. Pregunta de investigación y objetivos

## 3.1 Pregunta de investigación

¿En qué medida la incorporación de evidencias técnicas complementarias y un clasificador supervisado permite distinguir hallazgos sustentados de hallazgos incorrectos o inciertos, en comparación con aceptar directamente los resultados de herramientas de pentesting?

## 3.2 Objetivo general

Diseñar e implementar un sistema experimental que integre los hallazgos de Nmap y Nikto, los verifique con evidencia técnica independiente y evalúe si un clasificador supervisado ayuda a identificar los hallazgos confiables, frente a aceptar directamente lo que reportan las herramientas.

## 3.3 Objetivos específicos

1. **Construir un laboratorio controlado** con servicios web y de red en contenedores Docker, organizado en escenarios en pares que el escáner observa igual pero cuyo estado real difiere, y registrar en cada uno los controles internos que prueban ese estado (configuración efectiva, `stat`, `/proc`, registros del servidor). *Se desarrolla en 6.2.1.*
2. **Obtener y normalizar los reportes de Nmap y Nikto**: conservar los reportes originales junto con el comando, la salida y el código de retorno de cada adquisición, y convertirlos a una estructura común (activo, servicio, herramienta, tipo de observación, evidencia y escenario) sin perder su procedencia. *Se desarrolla en 6.2.2 y 6.2.3.*
3. **Diseñar un procedimiento de verificación independiente** que, a partir de controles externos (curl y OpenSSL), clasifique cada afirmación del escáner como `SUSTENTADO`, `DESCARTADO` o `INDETERMINADO`, según una regla de adjudicación explícita y documentada. *Se desarrolla en 6.1 y 6.2.4.*
4. **Implementar un clasificador supervisado** interpretable que use atributos técnicos y las evidencias complementarias, evaluado con validación por grupos para que un mismo escenario no aparezca a la vez en entrenamiento y en prueba. *Se desarrolla en 6.2.5.*
5. **Comparar las decisiones automáticas con el estado real del laboratorio** mediante precisión, *recall*, F1, falsos positivos, falsos negativos y tasa de abstención de tres decisores: aceptar el reporte (B0), la verificación determinista (B1) y el clasificador (M1). El clasificador se congela antes de evaluarlo sobre escenarios reservados que no vio. *Se desarrolla en 6.2.6, 6.4 y 7.*
