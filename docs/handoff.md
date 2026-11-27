# Handoff — TP Final SOR2 A6-B

> **Registro histórico.** La normalización y B0/B1 que se proponen abajo ya están implementados. Para retomar, empezá por el [plan vigente de ampliación del dataset](plan-ampliacion-dataset.md) y la [comparación reproducible](../results/comparacion-b0-b1.md).

## Retomar en la próxima sesión

Continuar **en español**, paso a paso. El usuario ya entiende cómo Nmap determina el estado de un puerto, cómo leer la salida de Nikto y qué distingue B0, B1 y M1.

**Estado actual:** los seis escenarios del [catálogo de Nginx](escenarios-nginx.md) se levantaron en Debian y respondieron como se esperaba. La [primera auditoría HTTP propia](../results/2026-11-21-cabeceras.md) dejó tres avisos `SUSTENTADO` y tres controles sin aviso. Después, la [corrida de Nikto limitada a `GET /`](../results/2026-11-21-nikto-cabeceras.md) dio 15 avisos `SUSTENTADO`: tres del contraste y doce repetidos de fondo. No hubo `DESCARTADO` ni `INDETERMINADO`. Para cerrar el caso previo de `nginx-prueba`, la [respuesta HTTP ya quedó anotada](apuntes/04-verificar-un-hallazgo.md#primera-prueba-en-debian); falta conservar la línea original de Nikto y documentar que se trataba del mismo contenedor y configuración.

### Qué se observó en la sesión

- El usuario compartió una ejecución de Nikto 2.6.1 contra el Nginx de prueba en `http://127.0.0.1:8080`, con `-Plugins headers`: `Platform: Unknown`, `Server: nginx/1.30.7`, 39 solicitudes, 0 errores y 5 avisos. Los avisos `[013587]` correspondían a `Strict-Transport-Security`, `Permissions-Policy`, `X-Content-Type-Options`, `Content-Security-Policy` y `Referrer-Policy` ausentes en `/`.
- El usuario informó otra ejecución de unas 8.000 solicitudes, pero no compartió el comando ni la salida completa. No asumir que usó los mismos módulos. Son solicitudes HTTP sobre TCP, no un conteo de paquetes, conexiones ni rutas únicas. Nikto puede probar rutas conocidas y repetir rutas con otros métodos o cabeceras.
- `docker logs --tail 20 nginx-prueba` mostró que Nginx recibió un `GET` a una ruta de archivo `.inf` y no encontró el archivo en su raíz web. Se compartió una línea del **registro de errores**, no la línea del **registro de acceso**. Un `404` es esperable pero no quedó confirmado para esa solicitud. Un `[error]` de Nginx y un error de ejecución de Nikto no son lo mismo; un `404` válido no cuenta como error de Nikto por sí solo.
- Se instaló Nikto 2.6.1 en macOS con Homebrew. Un intento fallido desde el Mac apuntó a `192.164.64.6` en vez de `192.168.64.6`. Se explicó el túnel SSH como alternativa para no exponer Nginx; no se confirmó que se usara. `-nocheck` omite la comprobación de actualizaciones sin cambiar las comprobaciones HTTP.

### Apuntes que ya quedaron en el repo

El [índice de apuntes](apuntes/00-index.md), enlazado desde el README, reúne notas sobre laboratorio y Nmap; lectura de Nikto; HTTP, HTTPS y cabeceras; verificación manual; y [diseño de escenarios y evaluación](apuntes/05-escenarios-y-evaluacion.md). La clave metodológica es separar **lo que anuncia el servidor**, **lo que infiere la herramienta** y **lo que demuestra la evidencia independiente**. También conviene separar la presencia de una cabecera de su aplicabilidad: la ausencia de HSTS en HTTP sobre una IP no implica que añadirla ahí vaya a proteger al navegador.

## Contexto y objetivo

El usuario está aprendiendo pentesting y ML. Tiene experiencia previa con un modelo de regresión lineal. Prefiere avanzar paso a paso, entendiendo los conceptos antes de implementar una arquitectura compleja.

La consigna vigente es `docs/consignas/TPFinal_SOR2_A6_Hallazgos_ML.docx.pdf`. Leerla antes de diseñar el laboratorio o el dataset; no confundir con la propuesta original A6 ni asumir que `tema-tp-final.md` está actualizado.

Objetivo: verificar hallazgos de Nmap y Nikto mediante evidencia independiente y comparar:

- B0: aceptación directa de los hallazgos positivos.
- B1: reglas técnicas explícitas.
- M1: clasificador supervisado sencillo.

Referencia: SUSTENTADO / DESCARTADO / INDETERMINADO. No es predicción de criticidad CVSS ni entrenamiento únicamente con descripciones de CVE.

## Indicación del profesor

Benjamín respondió por correo que primero se construye un dataset de hallazgos de Nmap/Nikto, vinculándolos con CVE/CVSS cuando corresponda. El objetivo es evaluar el respaldo de los hallazgos, no predecir severidad. Pidió avanzar con la Fase 1 hasta donde se llegue y adjuntó la consigna ya descargada.

Existe acceso a Gmail mediante `gws`, pero no hace falta consultar el correo para continuar el desarrollo.

## Repositorio

Un único repositorio, organizado según la sección 8 de la consigna:

- `lab/`: servicios y escenarios reproducibles.
- `scans/`: adquisición y reportes originales.
- `parser/`: normalización.
- `verification/`: reglas y evidencia independiente.
- `ml/`: variables, entrenamiento y evaluación.
- `data/`: casos y etiquetas.
- `results/`: decisiones y métricas.
- `reports/`: reportes automáticos.
- `informe/`: informe académico.
- `docs/`: consignas y documentación de trabajo.

La mayoría de las carpetas solo tienen `.gitkeep`. `README.md` describe alcance y estructura; aún no documenta un pipeline implementado. Se eliminó `draft-mail-profesor.md` con autorización del usuario.

Último commit al preparar este handoff:

`3b11d58 chore: initialize A6-B project structure and Debian lab setup`

En esta sesión no se hizo commit ni push. Al preparar este handoff, el README tenía cambios y `docs/apuntes/` y `docs/handoff.md` aún no estaban versionados. Revisar `git status` antes de continuar.

## Entorno del usuario

- Host macOS; VM Debian en UTM.
- Última IP privada conocida de la VM: `192.168.64.6` (puede cambiar).
- Usuario SSH: `santiago`.
- Se logró conectar por SSH con contraseña. No guardar credenciales en el repositorio; pedirlas si hacen falta o usar claves.
- Docker ya está instalado y el usuario confirmó que Zsh y el tema funcionan.
- El usuario compartió una ejecución de Nikto y logs de `nginx-prueba`. No se volvió a comprobar el estado del contenedor al cerrar la sesión; verificarlo al retomar.

### Setup reproducible

`lab/setup-debian.sh` debe ejecutarse dentro de Debian, como usuario normal con sudo. Instala/configura:

- Nmap, Git, herramientas de terminal y dependencias de Perl.
- Nikto 2.6.1 desde upstream.
- Docker Engine, Compose y Buildx desde el repositorio oficial de Docker.
- Detección de paquetes incompatibles: se detiene sin removerlos automáticamente.
- Servicio Docker y pertenencia del usuario al grupo `docker` (privilegios equivalentes a root; requiere nueva sesión).
- Oh My Zsh, tema `robbyrussell`, plugin Git, autosuggestions y syntax highlighting.
- Zsh como shell predeterminada.
- Migración de los bloques de `.zshrc` administrados por el setup, con backup si cambia; conserva el resto del archivo.

Se validó la sintaxis con `bash -n`. No se ejecutó de punta a punta la versión final del script en una VM limpia.

Oh My Zsh se instaló directamente en la VM por SSH y se modificó su `.zshrc`, preservando backup. Después se actualizó el script local para reflejar esa configuración. No asumir que la VM tiene el último código del repositorio local.

## Decisiones y conceptos ya conversados

- Recomendación: VM Linux en UTM + Docker Compose, sin Terraform/Ansible por ahora.
- No hace falta modo bridge para empezar. Primero probar red compartida/NAT; la accesibilidad depende del backend de UTM. Evitar exponer servicios de prueba a la LAN/Internet.
- Los escenarios son configuraciones de servicios, no seis distribuciones Linux ni seis VM.
- Contenedores Debian/Alpine comparten el kernel del entorno Docker; no representan sistemas operativos independientes como una VM.
- Mantener inicialmente el servidor y su versión, variando una configuración por vez.
- Nmap observa puertos y servicios desde la red; `-sV` no verifica toda la configuración ni confirma vulnerabilidades.
- Nikto examina servicios web; sus advertencias requieren interpretación.
- CVE identifica vulnerabilidades y CVSS expresa severidad; no confirman aplicabilidad.

### Comandos explicados para una prueba manual

Desde Debian, publicación solo local:

```bash
docker run -d --name nginx-prueba -p 127.0.0.1:8080:80 nginx:stable-alpine
curl http://127.0.0.1:8080/
nmap -sV -p 8080 127.0.0.1
```

Para acceder desde macOS con esa publicación local, usar el [túnel SSH documentado](apuntes/01-laboratorio-y-nmap.md#por-qué-desde-macos-es-distinto). No asumir que la IP de Debian o la interfaz de publicación siguen siendo las mismas. Publicar Nginx en la IP de la VM restringe la interfaz, no los clientes autorizados.

## Plan recomendado para continuar

1. Usar el [reporte validado de la segunda tanda](../results/2026-11-21-nginx-tanda2.md) como referencia para `S07`–`S10`. Los contenedores se levantaron en Debian; `r02` dio tres afirmaciones de Nmap sustentadas y confirmó las dos políticas TLS mediante comprobación directa.
2. Mantener las condiciones verificadas por separado de los avisos que se puedan adjudicar. Conservar las salidas originales por corrida y escenario.
3. Incorporar la normalización común de los XML de Nmap y los reportes de Nikto. La auditoría HTTP propia no sustituye esas herramientas para el entregable.
4. Etiquetar solo los hallazgos observados con su evidencia y razón. Los ejemplos sintéticos no son observaciones reales. Conservar `S01`–`S06` como piloto.
5. Implementar B0/B1 antes de ML y reservar configuraciones completas para prueba. Evaluar un clasificador sencillo si hay datos suficientes.

## Cuidados metodológicos esenciales

- Solo objetivos controlados y autorizados.
- Una configuración insegura no implica automáticamente una vulnerabilidad explotable.
- Un escenario negativo sin alerta no es un hallazgo DESCARTADO: para eso debe existir una alerta refutada por evidencia.
- No usar la decisión del escáner como verdad de referencia.
- No convertir indeterminados automáticamente en negativos.
- Evitar fuga de información desde las etiquetas a las variables predictivas.
- Separar entrenamiento y prueba por escenarios/configuraciones independientes.
- Seis escenarios no garantizan datos suficientes para ML; repetir escaneos no crea ejemplos independientes.
- Comparar B0/B1/M1 en el mismo conjunto de prueba y distinguir detección inicial de verificación.
- No asumir que ML superará a las reglas ni fabricar resultados si faltan datos.
