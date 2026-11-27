# Consulta sobre la regla de adjudicación — TP Final SOR2 A6-B

**Asunto:** TP Final A6-B — primeros hallazgos refutados y criterio de adjudicación

Hola, Benjamín:

Te cuento cómo avancé con el laboratorio. Hasta la tanda anterior, las 23 afirmaciones adjudicadas habían quedado todas sustentadas: en esos escenarios el escáner observaba lo mismo que el control. Por eso armé cuatro tandas nuevas a partir de la heurística de cada aviso, leída en el código de Nikto 2.6.1. Usé pares de escenarios de una misma base: en uno la señal que usa la herramienta es engañosa y en el otro no.

| Familia | Qué mira la herramienta | Ejemplo refutado |
| --- | --- | --- |
| Métodos HTTP | Nikto y Nmap leen solo la cabecera `Allow` | Se anuncia `PUT`, pero el `PUT` real devuelve `405`. |
| ETag | Cualquier ETag de 3 campos se toma como «inodo-tamaño-mtime» | El inodo informado no coincide con `stat`. |
| Soft-404 | Hash de la respuesta comparado con el de una ruta aleatoria | Una página de reserva con un token por solicitud hace que se informen como encontrados recursos que no existen. |
| Identificación | Nombre del servicio por tabla de puertos; banner `Server` | MySQL en un puerto donde no hay MySQL; «Apache/2.4.49» en un servidor que no es Apache. |

Contando por mecanismo y escenario, y no por cada aviso repetido, hoy tengo **8 unidades refutadas** y **6 grupos con casos sustentados y refutados**. Las etiquetas todavía son provisionales. Con esto ya podría separar entrenamiento y prueba por grupo y que ambos lados tengan las dos clases.

Para etiquetar fijé una regla. Muchos avisos son literalmente ciertos y lo que falla es lo que implican: «'PUT' method could allow clients to save files» es cierto como lectura del `Allow`, pero falso como capacidad. Mi criterio es:

1. **Afirmación adjudicable:** evalúo el hecho que el aviso atribuye a la instancia (el método funciona, el recurso existe, ese software atiende el puerto), no el texto ni el impacto.
2. **Métricas separadas:** separo los avisos que solo describen la respuesta, como una cabecera ausente, de los que infieren algo sobre el servicio, e informo las métricas aparte. Todos los refutados son de este segundo tipo.
3. **Unidad de conteo:** cuento mecanismo × escenario. Por ejemplo, 919 rutas «encontradas» por la misma página de reserva cuentan como una unidad.

**¿Te parece correcto este criterio?** El caso dudoso es Nikto «Apache/2.4.49 appears to be outdated» sobre un servidor que no es Apache. Lo etiqueto como refutado, porque leo la afirmación como «corre Apache 2.4.49». Si preferís la lectura textual («el banner anuncia 2.4.49»), quedaría sustentado, y cambio la regla en ese sentido.

El detalle está en `verification/reglas-adjudicacion.md` del repositorio.

Gracias,  
Santiago
