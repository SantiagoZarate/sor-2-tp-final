# 1. Resumen ejecutivo

Los escáneres automáticos como Nmap y Nikto producen avisos que no siempre corresponden al estado real del servicio examinado, porque muchas veces infieren un hecho a partir de una señal indirecta. El analista que acepta esos avisos sin comprobarlos confirma problemas inexistentes; el que los descarta sin comprobarlos puede pasar por alto problemas reales. Este trabajo estudia en qué medida la evidencia técnica complementaria y un clasificador supervisado permiten distinguir los hallazgos sustentados de los incorrectos.

Se construyó un laboratorio de 48 escenarios en contenedores, con pares de servicios que el escáner observa igual pero cuyo estado real difiere y se comprueba con controles internos. Sobre esos escenarios se compararon tres decisiones: aceptar el reporte, verificarlo con una regla explícita basada en pruebas externas, y usar un clasificador de regresión logística, evaluado con validación por grupos y congelado antes de probarlo con escenarios reservados.

La verificación redujo los falsos positivos de 10 a 3 sobre 30 casos, sin perder ningún hallazgo real, y se abstuvo cuando la evidencia no alcanzaba. Los tres errores restantes no pueden refutarse desde la red. El clasificador no superó a la regla: sobre 25 casos de prueba obtuvo una medida F1, que combina precisión y exhaustividad, de 0,81 frente a 0,91, aprendió sobre todo a copiarla y asignó probabilidades altas a casos erróneos.

El trabajo aporta un criterio práctico: los avisos que infieren un hecho a partir de otra capa necesitan verificación. También aporta un laboratorio reproducible con verdad conocida para medirlo.

**Palabras clave:** verificación de hallazgos, falsos positivos, escaneo de vulnerabilidades, aprendizaje supervisado, Nikto
