## 6.3 Análisis según el modelo OSI y las capas del sistema operativo

El proyecto es combinado: los escáneres observan servicios **a través de la red** (modelo OSI), y la verdad de cada escenario se establece **dentro del sistema operativo** de cada contenedor (sistema de archivos, procesos, configuración). Por eso el análisis recorre las dos pilas.

La idea que ordena esta sección es la siguiente. Los errores del escáner aparecen cuando, a partir de una señal de la capa de aplicación, **infiere un hecho de otra capa**:

- deduce que hay un inodo, que pertenece al sistema de archivos, a partir de una cabecera HTTP;
- deduce qué proceso atiende un puerto a partir de un banner o del número de puerto;
- deduce que un método funciona a partir de una cabecera que solo lo anuncia.

Verificar consiste en bajar a la capa donde ese hecho realmente ocurre.

### Modelo OSI

| Capa 7 | Aplicación |
| --- | --- |
| **Rol en el proyecto** | Es la capa donde trabajan Nikto, el script `http-methods` de Nmap y casi todos los controles externos. Concentra casi todas las tandas, incluidas las cuatro familias refutables. |
| **Protocolos o mecanismos** | HTTP/1.1: métodos (`OPTIONS`, `PUT`, `DELETE`, `MOVE`), WebDAV (`PROPFIND`), cabeceras (`Allow`, `ETag`, `Server`, `Content-Length`, `Last-Modified`, cabeceras de seguridad), códigos de estado (200, 401, 403, 404, 405), autenticación Basic, índices automáticos de directorio y respuestas de reserva (soft-404). |
| **Amenazas y mitigaciones** | **Escritura remota de archivos** con `PUT` o WebDAV (S28, S30) → deshabilitar los métodos (`dav_methods` o `Dav` solo donde haga falta), restringirlos con `limit_except` / `LimitExcept` (S31, S48) o exigir autenticación (S47). **Fuga de metadatos del sistema de archivos por el ETag** (S32, CVE-2003-1418; NIST, 2003) → `FileETag MTime Size` en Apache (S33). **Listado de directorios** (S14, S16, S18) → deshabilitar el índice automático. **Recursos expuestos** (S20–S25) → no publicar archivos sensibles en el docroot. **Identificación por banner** (S40) → no confiar en el banner para decidir, y verificar el software real. |

| Capa 6 | Presentación |
| --- | --- |
| **Rol en el proyecto** | Cifrado del canal en S09 y S10, que solo difieren en la política de versiones de TLS. |
| **Protocolos o mecanismos** | TLS 1.2 y 1.3; certificado de laboratorio; directiva `ssl_protocols` de Nginx; prueba de negociación con `openssl s_client`. |
| **Amenazas y mitigaciones** | **Aceptar versiones de protocolo más débiles** que las que fija la política (S09 acepta TLS 1.2) → `ssl_protocols TLSv1.3` (S10 rechaza TLS 1.2 con `alert protocol version`). En esta tanda la condición se verificó solo con OpenSSL, sin escáneres, y quedó registrada como «no evaluada por el escáner». Por eso TLS no forma parte de la comparación B0/B1/M1, y queda como cobertura pendiente para un trabajo futuro (por ejemplo, con el script `ssl-enum-ciphers` de Nmap). |

| Capa 4 | Transporte |
| --- | --- |
| **Rol en el proyecto** | Descubrimiento de puertos e identificación de servicios. Nmap usa el escaneo por conexión TCP completa (`-sT`), que no requiere privilegios de administrador. |
| **Protocolos o mecanismos** | TCP: establecimiento de conexión y estado del puerto (abierto o cerrado). Detección de servicio por sondeo (`-sV`) frente a la deducción por la tabla de puertos conocidos (`nmap-services`). Sondas propias que abren la conexión y esperan un saludo. |
| **Amenazas y mitigaciones** | **Identificación incorrecta por número de puerto**: la tabla de puertos de Nmap nombra `mysql` a lo que escucha en 3306 aunque sea un servidor HTTP (S42) o un servicio que no responde (S43) → sondeo activo del protocolo antes de aceptar el nombre. Desde afuera, un servicio que acepta la conexión y nunca responde no se puede identificar: ahí B1 se abstiene. **Servicios expuestos por error** → publicar solo los puertos necesarios. |

| Capa 3 | Red |
| --- | --- |
| **Rol en el proyecto** | Direccionamiento del laboratorio. Los puertos se publican solo en la interfaz de bucle local (`127.0.0.1`) de la VM. Cada proyecto de Compose crea su propia red puente con direcciones privadas, y en la tanda de identificación Nmap apunta a la IP del contenedor en esa red (por ejemplo, `172.23.0.6`) para ver el puerto real 3306. |
| **Protocolos o mecanismos** | IPv4; interfaz de bucle local; red puente de Docker con NAT del puerto publicado; red de la VM sobre el hipervisor del host. Nmap con `-Pn -n`: sin descubrimiento de hosts y sin resolución DNS. |
| **Amenazas y mitigaciones** | **Exposición accidental de servicios vulnerables**: S40 corre un Apache 2.4.49 real, una versión con una vulnerabilidad conocida de recorrido de rutas (CVE-2021-41773; NIST, 2021), y S28 y S30 aceptan escritura anónima → publicarlos solo en `127.0.0.1` dentro de una VM, de modo que no son alcanzables desde la red local del equipo. **Escaneo de sistemas de terceros** → los objetivos se fijan en los scripts y nunca se escanean rangos de red. |

Las capas 1, 2 y 5 no intervienen de forma relevante: todo el tráfico es local a la VM, y las sesiones de HTTP no dependen de un mecanismo propio de la capa de sesión.

### Capas del sistema operativo

| Capa del SO | Sistema de archivos |
| --- | --- |
| **Rol en el proyecto** | Es donde se define la verdad de la familia ETag y de la familia de métodos: si el primer campo del ETag es un inodo y si el `PUT` realmente escribió un archivo. |
| **Protocolos o mecanismos** | Inodos y metadatos (`stat`: inodo, tamaño, mtime); docroot en `tmpfs` (memoria, efímero); sistema de archivos del contenedor en solo lectura (`read_only`); montajes en solo lectura de la configuración; árbol del docroot antes y después del escaneo, y hash SHA-256 del archivo centinela. |
| **Amenazas y mitigaciones** | **Fuga de inodos**: un inodo ayuda a identificar el servidor físico detrás de un balanceador y es información interna que no debería salir → no incluirlo en el ETag. **Persistencia de archivos subidos** → docroot `tmpfs` y sistema de archivos en solo lectura: un `PUT` exitoso solo escribe en un directorio que desaparece al bajar el contenedor. |

| Capa del SO | Procesos |
| --- | --- |
| **Rol en el proyecto** | Es donde se define la verdad de la familia de identificación: qué programa atiende realmente el puerto, sin importar lo que diga el banner. |
| **Protocolos o mecanismos** | Inventario de procesos en `/proc` (ejecutable y línea de comando de cada PID), versión del binario instalado (`httpd -v`, `mariadbd --version`), configuración efectiva cargada (`nginx -T`, `httpd -M`) y registros del proceso servidor. |
| **Amenazas y mitigaciones** | **Banner falso** (S41, un servidor Python, y S46, un OpenResty, que se anuncian como Apache 2.4.49) → lleva a decisiones equivocadas, como parchear un Apache que no existe. Desde la red no se puede detectar si el banner coincide con lo esperado; la mitigación es un inventario interno de procesos y binarios. **Ocultamiento de versión** (S08, `server_tokens off`) → reduce la información que obtiene un atacante, pero no reemplaza la actualización. |

| Capa del SO | Aislamiento: contenedores y máquina virtual |
| --- | --- |
| **Rol en el proyecto** | Separa los escenarios entre sí, separa el laboratorio del equipo personal y garantiza que cada corrida parta del mismo estado. |
| **Protocolos o mecanismos** | Espacios de nombres del núcleo Linux (procesos, red, montajes) y *cgroups* que usa Docker; imágenes fijadas por *digest*; un proyecto de Compose con nombre propio por corrida; una VM Debian sobre el hipervisor del host. |
| **Amenazas y mitigaciones** | **Contaminación entre corridas** (archivos subidos, registros previos) → contenedores efímeros y un directorio de evidencia nuevo por corrida. **Escape de un servicio vulnerable hacia el host** → los escenarios corren dentro de una VM y no en el sistema personal; los escáneres también corren en la VM. |

| Capa del SO | Usuarios y permisos |
| --- | --- |
| **Rol en el proyecto** | Permite atribuir el resultado de un control a la configuración del servidor y no a un permiso del disco. |
| **Protocolos o mecanismos** | Usuario sin privilegios de cada servidor (`nginx`, UID 101; `www-data`, UID 33) como dueño del docroot `tmpfs`; montajes de configuración en solo lectura; credenciales de S47 generadas al arrancar, que no se guardan. |
| **Amenazas y mitigaciones** | **Atribución errónea de un rechazo**: si S29 rechazara el `PUT` por permisos, el aviso podría ser falso por un motivo distinto del que se estudia → docroot escribible por el usuario del servidor en los dos escenarios del par. **Fuga de credenciales en la evidencia** → la contraseña de S47 se genera aleatoriamente al arrancar y nunca se registra; por la misma razón no se capturó el registro de MariaDB en S44. |
