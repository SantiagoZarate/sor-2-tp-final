# Diseño de escenarios y evaluación

## Por qué empezar con Nginx

Nginx puede ser **servidor web** o **proxy inverso**. En esta prueba sirve un archivo local: actúa como servidor web. Actuaría como proxy inverso si reenviara la solicitud a una aplicación detrás de él.

Para el primer par, mantené el mismo servidor, versión, protocolo y ruta. Cambiá solo si `GET /` devuelve `X-Content-Type-Options`. Así podés atribuir una diferencia a la cabecera y no a un cambio de servidor. [No hace falta TLS](03-http-y-cabeceras.md#cuándo-hace-falta-tls-en-el-laboratorio) para esa comparación.

La consigna permite distintos servidores. Si más adelante sumás Apache, probalo también con y sin la cabecera. Si todos los Nginx carecen de ella y todos los Apache la tienen, el modelo podría usar el nombre del servidor como atajo. Reservar un servidor no visto durante el entrenamiento permite explorar si el método funciona en otro servidor.

## Cuántos casos juntar

La [consigna, Actividad 1](../consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf#page=3), pide **al menos seis escenarios de configuración**, con casos con y sin el problema examinado. No fija una cantidad mínima de hallazgos ni una cuota por etiqueta. Como meta de trabajo, **10–20 hallazgos distintos y documentados** pueden servir para una primera tabla, pero no son un requisito ni garantizan que alcance para ML.

Repetir un escaneo no crea casos independientes. Y si en el escenario con la cabecera Nikto no alerta, eso sirve como control, pero no suma un **DESCARTADO**: para refutar un aviso, primero tiene que existir.

## Qué comparar después de armar el dataset

La `B` identifica los *baselines* (métodos de referencia) y la `M`, el modelo de *machine learning*. Los números distinguen los métodos; no indican un ranking. Se compara la misma afirmación con tres maneras de decidir.

| Método | Cómo decide | Ejemplo si Nikto dice «falta la cabecera» |
| --- | --- | --- |
| **B0 — Aceptación directa** | Acepta los hallazgos positivos del escáner. | Acepta el aviso sin comprobarlo. |
| **B1 — Reglas técnicas** | Aplica reglas escritas por nosotros. | Si un `GET` comparable no trae la cabecera, acepta el aviso; si la trae, lo descarta; si no hay una comprobación comparable, pide revisión. |
| **M1 — Clasificador supervisado** | Aprende de ejemplos etiquetados y predice para casos nuevos. | Puede predecir **SUSTENTADO** con los datos disponibles; eso no confirma el aviso por sí solo. |

La **etiqueta de referencia** se asigna aparte con evidencia independiente. Es la respuesta contra la que evaluamos los tres métodos, no lo que dijo Nikto ni lo que predijo el modelo. Si la misma salida de `curl` define la etiqueta y es toda la entrada de B1, que ambos coincidan no dice mucho. Para la comparación, se puede respaldar la etiqueta con la configuración efectiva del servidor y dejar que B1 use la respuesta HTTP.

Antes de ajustar reglas o entrenar, reservá escenarios completos para la prueba. Implementá primero B0 y B1. Si hay suficientes ejemplos, entrená M1 y compará los tres métodos en los mismos casos reservados. Si faltan ejemplos para una evaluación útil, documentá esa limitación.

## Qué distingue al frontal del backend

El **frontal** es el programa que recibe primero la conexión en el puerto publicado. El **backend** es el servidor al que el frontal puede reenviar la solicitud. En S11, `cliente → Apache`: Apache recibe la conexión. En S12 y S13, `cliente → Nginx → Apache`: Nginx es el frontal y Apache es el backend. El cliente puede ver la cabecera real `Server: Apache` aunque la conexión inicial haya llegado a Nginx. Esa huella no atribuye el producto al frontal.

La [comparación B0/B1](../../results/comparacion-b0-b1.md) separa estos casos derivados de los hallazgos literales. El [plan de ampliación](../plan-ampliacion-dataset.md) explica qué datos faltan antes de entrenar M1.

## Hilo para la presentación

1. **Qué dijo Nikto:** faltaba una cabecera en `GET /`.
2. **Qué comprobamos:** un `GET` independiente permite verificar la ausencia en esa respuesta, no demostrar una vulnerabilidad explotable.
3. **Qué controlamos:** mismo servidor y misma ruta, cambiando solo la cabecera.
4. **Qué queremos medir:** cuándo verificar con reglas o usar un modelo mejora la aceptación directa de avisos.
