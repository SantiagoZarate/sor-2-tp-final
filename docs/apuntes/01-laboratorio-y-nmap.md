# Laboratorio local y Nmap

## Primer servicio: Nginx en Debian

Desde la VM Debian:

```bash
docker run -d --name nginx-prueba -p 127.0.0.1:8080:80 nginx:stable-alpine
curl -i http://127.0.0.1:8080/
```

Docker publica el puerto `80` del contenedor en el `8080` de la **VM**, solo en su interfaz de loopback. La respuesta esperada es `200 OK` con la página de bienvenida de Nginx. `stable-alpine` es una etiqueta que puede cambiar; no identifica por sí sola una versión reproducible de la imagen.

## ¿Qué mide Nmap?

Desde Debian:

```bash
nmap --reason -sV -p 8080 127.0.0.1
```

- `-p 8080` selecciona ese puerto. Un rango como `-p 1023-65436` incluye ambos extremos; para esta prueba alcanza con un puerto. Sin `-p`, Nmap usa por defecto los 1.000 puertos más comunes del protocolo escaneado.
- En un escaneo TCP SYN (`-sS`), un `SYN-ACK` indica **abierto**, un `RST` indica **cerrado**, y el silencio tras los reintentos o ciertos errores ICMP llevan a **filtrado**. En este último caso, el escáner no puede determinar desde su posición si el puerto está abierto o cerrado.
- Sin los permisos necesarios para el escaneo SYN, Nmap normalmente usa TCP connect (`-sT`): le pide al sistema operativo que intente completar una conexión TCP.
- `--reason` muestra por qué se asignó el estado. `-sV` envía sondas adicionales para inferir qué servicio y versión responden; no confirma una vulnerabilidad.

## ¿Por qué desde macOS es distinto?

`127.0.0.1` apunta a la máquina donde se ejecuta el cliente. En el Mac no apunta a Debian, y el puerto `8080` de la VM no acepta conexiones directas desde el Mac cuando está publicado solo en loopback.

Si ya funciona el acceso SSH, se puede usar un túnel sin publicar Nginx en la red. Desde el Mac, reemplazá `USUARIO_VM` e `IP_VM` por los datos actuales de Debian:

```bash
ssh -N -L 127.0.0.1:18080:127.0.0.1:8080 USUARIO_VM@IP_VM
```

Con esa terminal abierta, probá `curl -i http://127.0.0.1:18080/` en otra terminal del Mac. La conexión entra por el puerto `18080` del Mac y sale hacia el `8080` local de Debian. Si falla, confirmá primero la IP actual de la VM y que `curl` funcione dentro de Debian.
