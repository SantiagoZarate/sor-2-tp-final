# S13: cuándo una revisión queda `INDETERMINADO`

`S13` sirve para comprobar qué pasa cuando un revisor puede consultar un endpoint HTTP, pero no tiene acceso al inventario ni a la configuración. La pregunta, igual que en [S11–S12](escenarios-http-con-proxy.md), es **si el producto identificado por Nmap es el programa que recibe la conexión HTTP publicada**.

## Diseño

[Docker Compose](../lab/http-evidencia-limitada/compose.yaml) levanta Nginx con el puerto `127.0.0.1:18093` publicado en Debian. Apache solo está en la red de Compose, sin puerto publicado en la VM. Sirve una página estática y su encabezado `Server` se conserva al pasar por Nginx. No cambiamos la topología ni el detector entre revisiones.

| Revisión | Evidencia habilitada | Cómo interpretar la decisión |
| --- | --- | --- |
| Externa | XML de Nmap y cabeceras de `GET /` con `curl`. | Si Nmap da un producto HTTP, B0 lo atribuye al frontal. La coincidencia entre Nmap y el banner no alcanza para verificar ese tramo. Si Nmap no da un producto, no hay atribución que revisar. |
| Con inventario | Puerto de Compose, configuración y versiones de ambos servicios. | La evidencia vincula el puerto con el componente frontal y permite confirmar o refutar la atribución. |

La [revisión automatizada](../verification/revisar-frontal-s13.py) solo lee los dos artefactos externos y registra la decisión antes de recoger el inventario. **No es una prueba doble ciego**: el inventario se excluye de la entrada de revisión, pero quien despliega el laboratorio conoce la topología. `INDETERMINADO` describe ese alcance de evidencia; no significa que el operador del laboratorio desconozca el estado real.

## Reproducir en Debian

Desde la raíz del repositorio, con Docker Compose, Nmap, `curl` y Python 3:

```bash
bash scans/adquirir-s13.sh preparar . scans/evidencia/otra-corrida-s13
bash scans/adquirir-s13.sh externa . scans/evidencia/otra-corrida-s13
bash scans/adquirir-s13.sh inventario . scans/evidencia/otra-corrida-s13
```

El directorio de corrida debe ser nuevo. Cada fase guarda comando, stdout, stderr y código de retorno bajo `S13/`. Para repetir la revisión externa de una corrida existente sin levantar nada, podés ejecutar:

```bash
python3 verification/revisar-frontal-s13.py scans/evidencia/2026-11-21-s13-r02/S13/externa
```

El [reporte de la corrida](../results/2026-11-21-s13.md) conserva ambas decisiones. Son dos revisiones de **una sola afirmación**; no se deben contar como dos ejemplos de entrenamiento ni usar la revisión indeterminada como un negativo.
