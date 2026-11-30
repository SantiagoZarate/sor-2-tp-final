## 6.2 Implementación por componente

Esta sección recorre los seis componentes de la Figura 1. Para que se puedan comparar entre sí, los ejemplos siguen un mismo caso de punta a punta: el par **S28/S29** de la familia de métodos HTTP, en la corrida `r02` (VM Debian).

### 6.2.1 Laboratorio

El laboratorio tiene 48 escenarios agrupados en tandas. Cada tanda es un proyecto de Docker Compose (`lab/<tanda>/compose.yaml`) con sus archivos de configuración versionados.

| Escenarios | Tanda | Qué se varía |
| --- | --- | --- |
| S01–S06 | Cabeceras de seguridad | Cabeceras presentes o ausentes en Nginx. |
| S07–S10 | Nginx, segunda tanda | Versión anunciada frente a instalada; política TLS. |
| S11–S13 | HTTP con proxy | Servicio directo frente a servicio detrás de un proxy inverso. |
| S14–S19 | Listado de directorios | Índice automático habilitado o deshabilitado (Nginx, Apache y Python). |
| S20–S25 | Recursos públicos | Archivos expuestos frente a ausentes. |
| S26–S27 | Acceso a recursos | Recurso protegido frente a no protegido. |
| S28–S31, S47–S48 | **Métodos HTTP** | Métodos anunciados en `Allow` frente a métodos que funcionan. |
| S32–S35, S45 | **ETag con inodo** | ETag con inodo real frente a un ETag de tres campos sin inodo. |
| S36–S39 | **Soft-404 dinámico** | Página de reserva con un valor distinto por solicitud frente a uno fijo. |
| S40–S44, S46 | **Identificación de servicios** | Producto real frente a banner falso; servicio por tabla de puertos. |

Las tandas en negrita son las **familias refutables**: se diseñaron para que la heurística del escáner falle en un escenario y acierte en su par.

**Un par de escenarios.** S28 y S29 usan la misma imagen de Nginx y el mismo docroot escribible por el usuario del servidor, y anuncian la misma cabecera `Allow`. Lo único que cambia es el archivo de variante que incluye cada uno.

*Fragmento 1. Configuración común del par S28/S29 (`lab/metodos-http/nginx/default.conf`).*

```nginx
location / {
    # Nginx no atiende OPTIONS por sí mismo: el anuncio es idéntico en S28 y S29.
    if ($request_method = OPTIONS) {
        add_header Allow "GET, HEAD, OPTIONS, PUT, DELETE" always;
        return 204;
    }
    include /etc/nginx/sor2-metodos.conf;
}
```

*Fragmento 2. Variante de cada escenario (`lab/metodos-http/nginx/escritura.conf` y `solo-anuncio.conf`).*

```nginx
# S28: el módulo DAV atiende PUT y DELETE sobre la raíz (tmpfs propiedad de nginx).
dav_methods PUT DELETE;
dav_access user:rw group:r all:r;
create_full_put_path off;

# S29: sin dav_methods; el módulo estático rechaza PUT y DELETE con 405.
# La raíz sigue siendo un tmpfs escribible por nginx, igual que en S28.
```

Así, si S29 rechaza el `PUT`, no es por falta de permisos en el disco: es porque el servidor no implementa el método. Esa diferencia es invisible para un escáner que solo lee `Allow`.

**Reproducibilidad y aislamiento.** El `compose.yaml` fija la versión exacta de cada imagen, monta la configuración en solo lectura, usa un docroot en memoria (`tmpfs`) que se borra al bajar el contenedor y publica el puerto solo en la interfaz local.

La VM se prepara con `lab/setup-debian.sh`, que instala Docker, Compose y Nmap. Nikto no está en los repositorios configurados de la VM, así que se clonó desde su repositorio oficial (`github.com/sullo/nikto`, etiqueta `2.6.1`) y se ejecuta sin instalarlo en el sistema. Es la misma versión que se usó en macOS.

### 6.2.2 Adquisición

Cada tanda tiene un script `scans/adquirir-<tanda>.sh`. El script levanta los contenedores, registra el entorno (versiones de Docker, Nmap, Nikto y curl; *digest* de cada imagen), ejecuta los escáneres y los controles, y baja los contenedores. Cada corrida escribe en un directorio nuevo, así que nunca sobrescribe una anterior.

Todos los comandos pasan por una misma función, `capture`, que guarda el comando exacto, su salida estándar, su salida de errores y su código de retorno.

*Fragmento 3. Función de captura de evidencia (`scans/lib/evidencia.bash`).*

```bash
capture() {
    local dir=$1 name=$2 status=0
    shift 2
    {
        printf 'utc=%s\n' "$(date -u +%FT%TZ)"
        printf 'cwd=%q\n' "$PWD"
        printf 'comando:'
        printf ' %q' "$@"
        printf '\n'
    } > "$dir/$name.comando.txt"
    "$@" > "$dir/$name.stdout.txt" 2> "$dir/$name.stderr.txt" || status=$?
    printf '%s\n' "$status" > "$dir/$name.exit.txt"
    return "$status"
}
```

**Escáneres.** Los comandos se ejecutaron tal como figuran en la evidencia de S29. Nmap usa `-sV` para la detección de versiones y el script `http-methods`, y Nikto se limita a los plugins de la familia.

*Fragmento 4. Comandos de Nmap y Nikto sobre S29 (`scans/evidencia/2026-11-27-metodos-http-r02/S29/*.comando.txt`; rutas abreviadas).*

```sh
nmap -Pn -n -sT -sV --version-light -p 18129 --script http-methods \
     -oN S29/nmap.txt -oX S29/nmap.xml 127.0.0.1

nikto -host http://127.0.0.1:18129/ -nocheck -nointeractive -nolookup -nossl \
      -Plugins 'httpoptions;put_del_test;report_json' -timeout 5 \
      -Format json -output S29/nikto.json
```

Los dos escáneres informan que S29 acepta `PUT` y `DELETE`.

*Fragmento 5. Salida de Nikto y Nmap sobre S29 (extracto).*

```text
+ Server: nginx/1.30.7
+ [999990] OPTIONS: Allowed HTTP Methods: GET, HEAD, OPTIONS, PUT, DELETE .
+ [400001] HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server.
+ [400000] HTTP method ('Allow' Header): 'DELETE' may allow clients to remove files on the web server.

18129/tcp open  http    nginx 1.30.7
| http-methods:
|   Supported Methods: GET HEAD OPTIONS PUT DELETE
|_  Potentially risky methods: PUT DELETE
```

**Controles externos.** Se ejecutan con curl desde afuera del contenedor, igual que lo haría un analista. Para la afirmación de Nikto sobre `PUT`, el control intenta subir un archivo centinela.

*Fragmento 6. Control externo de `PUT` en S28 y S29 (extracto).*

```sh
curl --silent --dump-header - --request PUT \
     --data-binary @centinela.txt http://127.0.0.1:18128/sor2-centinela-S28.txt
# S28 → HTTP/1.1 201 Created

curl --silent --dump-header - --request PUT \
     --data-binary @centinela.txt http://127.0.0.1:18129/sor2-centinela-S29.txt
# S29 → HTTP/1.1 405 Not Allowed
```

**Controles internos.** Se ejecutan dentro del contenedor con `docker compose exec`. Solo los usa la referencia: configuración efectiva (`nginx -T`), montajes, árbol del docroot antes y después del escaneo, presencia del archivo centinela y registro de acceso.

*Fragmento 7. Control interno: ¿apareció el archivo en el disco de S29?*

```sh
docker compose exec -T s29-nginx-solo-anuncio sh -c \
  'if [ -f "$1" ]; then ls -lan "$1"; sha256sum "$1"; else printf "AUSENTE %s\n" "$1"; fi' \
  sh /usr/share/nginx/html/sor2-centinela-S29.txt
# → AUSENTE /usr/share/nginx/html/sor2-centinela-S29.txt
```

El resultado de una corrida es un directorio por escenario, con un juego de archivos por comando. La organización completa de la evidencia está en el Anexo C.2.

### 6.2.3 Normalización

`parser/normalizar.py` lee el manifiesto `parser/reportes.csv`, que indica qué reporte nativo corresponde a cada corrida y escenario, y emite una observación por aviso en formato JSON Lines. Con todas las corridas, el resultado son 3870 observaciones. El parser usa solo `json` y `xml.etree` de la biblioteca estándar.

- **Nikto:** se clasifica cada aviso por su identificador (por ejemplo, `400001` → `metodos_http`).
- **Nmap:** se extraen el servicio, el producto y la versión de cada puerto, y se registra si el nombre del servicio se obtuvo por sondeo (`probed`) o solo por la tabla de puertos (`table`).

*Fragmento 8. Observación normalizada del aviso `400001` de Nikto en S29.*

```json
{
  "corrida": "2026-11-27-metodos-http-r02",
  "escenario": "S29",
  "herramienta": "nikto",
  "reporte": "scans/evidencia/2026-11-27-metodos-http-r02/S29/nikto.json",
  "activo": "127.0.0.1", "puerto": 18129, "servicio": "http",
  "fecha_utc": "2026-11-27T04:54:28+00:00",
  "id_nikto": "400001",
  "categoria": "metodos_http",
  "tipo_observacion": "metodo_anunciado",
  "afirmacion": {"campo": "msg", "valor": "HTTP method ('Allow' Header): 'PUT' method could allow clients to save files on the web server."},
  "ubicacion": "/0/vulnerabilities/1/msg",
  "evidencia": {"aviso": {"id": "400001", "method": "GET", "url": "/", "msg": "…"}}
}
```

Los campos `reporte` y `ubicacion` dan la **procedencia** exacta: el archivo y la posición dentro del JSON nativo de donde sale la observación. También queda registrado un defecto del reporte de Nikto: el aviso figura como `GET /`, aunque el plugin lo genera a partir de un `OPTIONS /`. La regla R6 corrige ese alcance antes de adjudicar.

### 6.2.4 Verificación: referencia y B1

Cada familia refutable es un módulo de `verification/familias/` con la misma interfaz:

- `afirmaciones()`: qué observaciones se adjudican, con su tipo (T1 o T2), su unidad y su grupo;
- `adjudicar()`: arma la **referencia** con todos los controles, internos y externos;
- `b1()`: decide con **evidencia externa** solamente.

**Referencia.** Para cada afirmación, `adjudicar()` escribe una fila en `data/<corrida>-referencias.csv` con la etiqueta, el motivo y las rutas de la evidencia que la sustenta.

*Fragmento 9. Fila de referencia del aviso de `PUT` en S29 (`data/2026-11-27-metodos-http-r02-referencias.csv`).*

```text
unidad:    S29·anuncio-allow          tipo: T2
etiqueta:  DESCARTADO
motivo:    El JSON registra GET /, pero httpoptions lo emite desde OPTIONS / (R6).
           PUT → 405; GET → 404; archivo en el contenedor: AUSENTE.
           nginx -T no habilita PUT en dav_methods; el módulo estático responde 405.
           El docroot es un tmpfs del usuario del servidor: el rechazo no se debe a permisos.
evidencia: S29/nginx-config.stdout.txt ; S29/montajes.stdout.txt ; S29/control-put.stdout.txt ; …
```

El motivo combina un control externo (el 405) con tres internos: el archivo no está, la configuración no habilita el método y los permisos lo permitirían. Esa combinación es la que exige la regla R7 para `DESCARTADO`.

**B1.** Es una función determinista y corta: lee la respuesta archivada del control externo que corresponde al aviso y la clasifica.

*Fragmento 10. B1 de la familia de métodos HTTP (`verification/familias/metodos_http.py`, simplificado).*

```python
OPERACIONES_B1 = {
    "400000": ("control-delete",),               # 'DELETE' may allow clients to remove files
    "400001": ("control-put",),                  # 'PUT' method could allow clients to save files
    "999977": ("control-propfind", "control-move"),  # WebDAV enabled
}

def clase_estado(estado):
    if estado is None:
        return None
    if 200 <= estado < 300:
        return "acepta"
    if estado in (403, 405):
        return "rechaza"
    return None                                  # 401, 5xx, sin respuesta: no concluyente

def b1(fila):
    """Solo respuestas HTTP de controles externos archivados; nunca archivos internos."""
    prefijos = OPERACIONES_B1.get(fila.get("id_nikto"))
    if not prefijos:
        return Decision(REVISAR, …)
    clases = [clase_estado(estado_de(respuesta_control(fila, p))) for p in prefijos]
    if all(c == "acepta" for c in clases):
        return Decision(CONFIRMAR, …)
    if all(c == "rechaza" for c in clases):
        return Decision(REFUTAR, …)
    return Decision(REVISAR, …)
```

El 401 cae a propósito en «no concluyente»: un método que pide credenciales puede funcionar con un usuario válido. Por eso B1 se abstiene en S47, el escenario reservado con autenticación.

Las otras tres familias siguen el mismo esquema, cada una con su propia evidencia externa:

| Familia | Evidencia de B1 (externa) | Evidencia adicional de la referencia (interna) |
| --- | --- | --- |
| Métodos HTTP | Respuesta archivada de `PUT`, `DELETE`, `MOVE` y `PROPFIND`; `Allow` de `OPTIONS`. | `nginx -T` / `httpd -M`, montajes, árbol, archivo centinela y registro. |
| ETag con inodo | Cabeceras de `curl --head`: se decodifica el ETag como Nikto y se compara el tamaño con `Content-Length` y el mtime con `Last-Modified`. | `stat` del archivo servido, `FileETag` efectivo y registro. |
| Soft-404 dinámico | Hash de la ruta informada, de su repetición y de una ruta aleatoria. | Normalización que conoce el token, árbol con SHA-256 y registro. |
| Identificación | Sondas externas (`curl`, saludo TCP) y el banner. | Inventario de `/proc`, binarios y versión instalada. |

### 6.2.5 Clasificador M1

**Datos.** `ml/dataset.py` arma una fila por unidad: 30 unidades T2 de desarrollo, 20 `SUSTENTADO` y 10 `DESCARTADO`. Las afirmaciones `INDETERMINADO` y las corridas reservadas quedan afuera. Cada fila tiene una clave de pliegue **familia × grupo**, que mantiene los pares juntos.

**Rasgos.** `ml/rasgos.py` calcula 30 rasgos binarios a partir de la misma evidencia externa que lee B1. Ninguno identifica el escenario, el puerto ni la corrida. Se agrupan así:

- familia y herramienta (5);
- decisión de B1 (3: confirmar, refutar o revisar);
- resultados de los controles de cada familia (22). Por ejemplo, `metodos_control_rechaza`, `etag_tamano_coherente`, `soft404_igual_a_aleatoria` o `ident_banner_contradice`.

**Modelo y validación.** Es una regresión logística con pesos de clase balanceados (hay el doble de `SUSTENTADO` que de `DESCARTADO`) y regularización `C=1.0`. Los hiperparámetros se fijaron antes de ver resultados. La validación deja afuera un grupo por vez: se entrena con todos los demás y se predice el grupo excluido. Solo se prueban los 6 grupos que tienen las dos clases, en total 25 de las 30 unidades de desarrollo. Las otras 5, agrupadas en tres pliegues de una sola clase, participan en el entrenamiento pero no se evalúan fuera de muestra.

*Fragmento 11. Modelo y validación dejando un grupo afuera (`ml/m1.py`, extracto).*

```python
def modelo():
    return LogisticRegression(class_weight="balanced", C=1.0, max_iter=1000, random_state=0)

def validar(filas):
    mixtos, _ = pliegues(filas)                      # grupos familia × grupo con ambas clases
    for nombre_pliegue, prueba in mixtos.items():
        entrenamiento = [f for f in filas if f["pliegue"] != nombre_pliegue]
        assert not {f["unidad"] for f in prueba} & {f["unidad"] for f in entrenamiento}
        for variante, columnas in VARIANTES.items():  # M1 y M1-sin-B1
            clasificador = modelo().fit(matriz(entrenamiento, columnas), objetivo(entrenamiento))
            proba = clasificador.predict_proba(matriz(prueba, columnas))[:, 1]
            for f, p in zip(prueba, proba):
                decisiones[f["unidad"]][variante] = CONFIRMAR if p >= UMBRAL else REFUTAR
```

La línea del `assert` es un control explícito: si una misma unidad apareciera en entrenamiento y en prueba, el programa se detiene.

La variante **M1-sin-B1** es el mismo modelo sin los tres rasgos de la decisión de B1. Sirve para medir si M1 aprende algo además de copiar la regla.

**Congelamiento.** Antes de crear los escenarios reservados, el modelo entrenado con las 30 unidades se guardó en `ml/modelo-m1.json` con sus hiperparámetros, la versión de scikit-learn, la lista de unidades de entrenamiento, el intercepto y los 30 coeficientes.

*Fragmento 12. Extracto de `ml/modelo-m1.json` (los cinco coeficientes de mayor peso).*

```json
{
  "modelo": "sklearn.linear_model.LogisticRegression",
  "hiperparametros": {"C": 1.0, "class_weight": "balanced", "solver": "lbfgs", "random_state": 0},
  "scikit_learn": "1.9.1",
  "umbral": 0.5,
  "intercepto": -1.050,
  "coeficientes": {
    "b1_confirmar": 1.535,
    "b1_refutar": -0.841,
    "b1_revisar": -0.694,
    "metodos_control_acepta": 0.597,
    "ident_banner_coincide": -0.544
  }
}
```

Los coeficientes ya muestran lo que confirman los resultados: los rasgos de mayor peso son la decisión de B1.

`ml/congelado.py` aplica el modelo sin scikit-learn: calcula la sigmoide del intercepto más la suma de cada coeficiente por su rasgo. Un test comprueba que da las mismas probabilidades que el modelo original.

### 6.2.6 Comparación y reportes

**Comparador.** `verification/comparar_familias.py` calcula las decisiones de B0 y B1 para todas las afirmaciones y recién después las cruza con la referencia. `ml/m1.py` agrega M1 sobre las unidades de prueba. Las métricas se informan con cuatro niveles de detalle:

- por unidad, que es la lectura principal;
- por familia;
- por corrida;
- por afirmación, solo como descripción.

T1 y T2 se informan por separado, y las corridas reservadas aparecen aparte. Las abstenciones de B1 (`REVISAR`) se cuentan como no confirmadas: si el aviso era sustentado, suman un falso negativo.

**Omisiones.** Las métricas anteriores parten de los avisos del escáner, así que no muestran los problemas que el escáner **no** reportó. `verification/omisiones.py` cruza un inventario de las condiciones sembradas en cada escenario (`data/condiciones-sembradas.csv`) con las observaciones normalizadas, para contar las omisiones.

**Gráficos.** `ml/graficos.py` genera cinco gráficos SVG: métricas, matriz de errores, probabilidades de M1, comparación por familia y detección. Son deterministas, y un test exige que los del repositorio coincidan con una regeneración.

**Reporte técnico por escenario.** `reports/generar.py` produce, para una corrida y un escenario, el documento que recibiría un analista. Para cada hallazgo muestra:

- el texto literal y la afirmación adjudicable;
- la procedencia: reporte, posición y comando;
- los controles ejecutados;
- la decisión de B0, B1 y M1;
- una acción recomendada.

El reporte separa siempre la **confianza estimada** de M1 de la **confirmación empírica** de los controles. El Anexo B reproduce el reporte de S47, el escenario reservado en el que B1 se abstiene.

**Reproducción.** Desde la raíz del repositorio, el núcleo corre con `python3` sin dependencias, y M1 y los gráficos con `uv`. La secuencia completa de comandos, con los tests, está en el Anexo C.3.
