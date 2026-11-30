# 1. Resumen ejecutivo

Los escáneres automáticos como Nmap y Nikto pueden inferir el estado de un servicio a partir de señales indirectas. Aceptar esos avisos sin comprobarlos puede confirmar problemas inexistentes; descartarlos sin comprobarlos puede dejar problemas reales sin atender. Este trabajo compara tres decisiones sobre los hallazgos reportados: aceptar el aviso (B0), aplicar reglas sobre controles externos (B1) y usar un clasificador supervisado.

El laboratorio comprende 48 escenarios. El conjunto de desarrollo reúne 30 unidades (mecanismo por escenario); de ellas, 25 se usaron para medir el rendimiento fuera de muestra mediante validación cruzada por grupos. B1 y la adjudicación de referencia comparten controles externos en tres familias, por lo que no son completamente independientes. La referencia incorpora además evidencia interna.

B1 redujo de 10 a 3 los falsos positivos sobre las 30 unidades y confirmó todos los hallazgos sustentados que ya habían sido reportados. Los controles utilizados no refutaron los tres errores residuales. Sobre las 25 unidades evaluadas, el clasificador obtuvo un F1 (media armónica de precisión y exhaustividad) de 0,81 frente a 0,91 de B1. Sus tres falsos negativos fueron hallazgos reportados que el modelo rechazó.

La comparación muestra qué errores corrige la regla, dónde la evidencia medida resulta insuficiente y qué errores agrega el clasificador. El análisis por capas ayuda a identificar qué evidencia conviene buscar para verificar cada afirmación.

**Palabras clave:** verificación de hallazgos, falsos positivos, escaneo de vulnerabilidades, aprendizaje supervisado, Nikto
