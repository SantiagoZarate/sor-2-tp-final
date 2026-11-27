#!/usr/bin/env bash
# Adquisición S40–S44 y S46: identificación de servicio, producto y versión.
# Portable a Bash 3.2 (macOS) y Bash 5 (Debian). Nikto corre en el host contra
# 127.0.0.1. Nmap escanea el puerto interno dentro de la red del proyecto Compose:
#   - NMAP_MODO=contenedor (predeterminado en macOS, r01): contenedor unido a la red,
#     destino = nombre de servicio;
#   - NMAP_MODO=local (predeterminado en Linux, r02): Nmap del host, destino = IP del
#     contenedor en la red bridge (en Linux el host la alcanza).
# Variables opcionales: NMAP_MODO, NMAP_IMAGEN, NMAP_DATOS, NIKTO_DIR, NIKTO_CONF,
# NIKTO_DB, NIKTO_PLUGINS.
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"

raiz=$(cd -- "$1" && pwd)
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
cd -- "$raiz"

# Herramientas que difieren entre macOS y GNU/Linux.
sistema=$(uname -s)
if command -v sha256sum > /dev/null; then sha256=(sha256sum); else sha256=(shasum -a 256); fi
if command -v timeout > /dev/null; then
    limite() { limite_cmd=(timeout "$1"); }
else
    limite() { limite_cmd=(perl -e 'alarm shift; exec @ARGV or die "exec: $!\n"' "$1"); }
fi

lab=lab/identificacion-servicios
proyecto="sor2-$(basename -- "$out")"
compose=(docker compose -p "$proyecto" -f "$lab/compose.yaml")
red="${proyecto}_default"

if [[ $sistema == Darwin ]]; then nmap_modo=${NMAP_MODO:-contenedor}; else nmap_modo=${NMAP_MODO:-local}; fi
nmap_imagen=${NMAP_IMAGEN:-instrumentisto/nmap:latest}
nmap_datos=${NMAP_DATOS:-/usr/share/nmap}

nikto_bin=$(command -v nikto)
runtime=$(mktemp -d)
if [[ $sistema == Darwin ]]; then
    nikto_conf=${NIKTO_CONF:-/opt/homebrew/etc/nikto.conf}
    nikto_db=${NIKTO_DB:-/opt/homebrew/var/nikto/databases}
    nikto_plugins=${NIKTO_PLUGINS:-/opt/homebrew/Cellar/nikto/2.6.1_1/share/nikto/plugins}
    nikto_pl=$nikto_bin
else
    nikto_dir=${NIKTO_DIR:-$HOME/.local/share/nikto-2.6.1/program}
    nikto_db=${NIKTO_DB:-$nikto_dir/databases}
    nikto_plugins=${NIKTO_PLUGINS:-$nikto_dir/plugins}
    nikto_pl=$nikto_dir/nikto.pl
    if [[ -n ${NIKTO_CONF:-} ]]; then
        nikto_conf=$NIKTO_CONF
    else
        # Copia temporal de la configuración de fábrica, sin consultas de actualización.
        nikto_conf=$runtime/nikto.conf
        sed 's/^UPDATES=.*/UPDATES=no/' "$nikto_dir/nikto.conf.default" > "$nikto_conf"
    fi
fi
cp -- "$nikto_conf" "$out/nikto.conf.txt"
limpiar() { rm -f -- "$runtime/nikto.conf"; rmdir -- "$runtime"; }
trap limpiar EXIT

# Evidencia de toda la corrida.
printf 'sistema=%s\nnmap_modo=%s\nsha256=%s\nlimite=%s\n' "$sistema" "$nmap_modo" "${sha256[*]}" \
    "$(command -v timeout > /dev/null && echo timeout || echo 'perl alarm')" > "$out/entorno.txt"
capture "$out" uname uname -a
capture "$out" bash-version bash --version
capture "$out" docker-version docker version
capture "$out" compose-version docker compose version
capture "$out" curl-version curl --version
capture "$out" python-host-version python3 -VV
capture "$out" nikto-version "$nikto_bin" -config "$nikto_conf" -Version
capture "$out" nikto-insumos "${sha256[@]}" "$nikto_bin" "$nikto_pl" "$nikto_conf" "$nikto_db/db_outdated" \
    "$nikto_plugins/nikto_core.plugin" "$nikto_plugins/nikto_outdated.plugin" \
    "$nikto_plugins/nikto_report_json.plugin" "$nikto_plugins/LW2.pm"
capture "$out" nikto-regla-outdated grep -n -E '^"600050",|^"600720",|^"600652",' "$nikto_db/db_outdated"
capture "$out" lab-insumos "${sha256[@]}" "$lab/compose.yaml" "$lab/inventario.sh" "$lab/sitio/index.html" \
    "$lab/python/banner_apache.py" "$lab/python/mudo.py" "$lab/openresty/nginx.conf" scans/sonda-saludo.py

if [[ $nmap_modo == contenedor ]]; then
    capture "$out" nmap-imagen docker image inspect "$nmap_imagen" \
        --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}} {{.Created}}'
    nmap_ref=$(awk '{ print $2 }' "$out/nmap-imagen.stdout.txt")
    [[ $nmap_ref == *@sha256:* ]]
    printf 'imagen_nmap=%s\n' "$nmap_ref" > "$out/nmap-imagen-fijada.txt"
    capture "$out" nmap-version docker run --rm "$nmap_ref" --version
    capture "$out" nmap-datos docker run --rm --entrypoint sh "$nmap_ref" -c '
        sha256sum /usr/share/nmap/nmap-services /usr/share/nmap/nmap-service-probes
        awk "\$2 == \"80/tcp\" || \$2 == \"3306/tcp\"" /usr/share/nmap/nmap-services'
elif [[ $nmap_modo == local ]]; then
    nmap=("$(command -v nmap)")
    printf 'nmap_local=%s\n' "${nmap[0]}" > "$out/nmap-binario.txt"
    capture "$out" nmap-version "${nmap[0]}" --version
    if command -v dpkg-query > /dev/null; then
        capture "$out" nmap-paquete dpkg-query -W -f '${Package} ${Version} ${Architecture}\n' nmap
    fi
    capture "$out" nmap-datos "${sha256[@]}" "$nmap_datos/nmap-services" "$nmap_datos/nmap-service-probes"
    capture "$out" nmap-puertos awk '$2 == "80/tcp" || $2 == "3306/tcp"' "$nmap_datos/nmap-services"
else
    printf 'NMAP_MODO desconocido: %s\n' "$nmap_modo" >&2
    exit 2
fi

capture "$out" compose-config "${compose[@]}" config
trap 'capture "$out" compose-down "${compose[@]}" down || true; limpiar' EXIT
limite 600
capture "$out" compose-up "${limite_cmd[@]}" "${compose[@]}" up -d --wait --wait-timeout 90
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
imagenes=()
while IFS= read -r imagen; do imagenes+=("$imagen"); done < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect \
    --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"
capture "$out" red docker network inspect "$red" \
    --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}} {{end}}{{range .Containers}}{{.Name}}={{.IPv4Address}} {{end}}'

# Índice → escenario. S45 pertenece a otra familia; S46 se agregó en r02.
ids=(S40 S41 S42 S43 S44 S46)
services=(s40-apache-real s41-apache-falso s42-http-en-3306 s43-mudo-en-3306 s44-mariadb-en-3306 s46-apache-falso-nginx)
host_ports=(18140 18141 18142 18143 18144 18146)
internos=(80 80 3306 3306 3306 80)
failed=0

for i in 0 1 2 3 4 5; do
    id=${ids[$i]}
    service=${services[$i]}
    host_port=${host_ports[$i]}
    interno=${internos[$i]}
    dir="$out/$id"
    mkdir -- "$dir"
    http_banner=0; mysql_puerto=0
    case $id in S40|S41|S46) http_banner=1 ;; *) mysql_puerto=1 ;; esac

    if [[ $nmap_modo == contenedor ]]; then
        destino=$service
        xml_dir=/out
        nmap=(docker run --rm --network "$red" -v "$dir:/out" "$nmap_ref")
    else
        if ! capture "$dir" ip docker inspect --format \
                "{{with index .NetworkSettings.Networks \"$red\"}}{{.IPAddress}}{{end}}" \
                "${proyecto}-${service}-1" ||
           ! [[ $(< "$dir/ip.stdout.txt") =~ ^[0-9]+(\.[0-9]+){3}$ ]]; then
            printf '%s: no se obtuvo la IP del contenedor\n' "$id" >&2
            failed=1
            continue
        fi
        destino=$(< "$dir/ip.stdout.txt")
        xml_dir=$dir
    fi
    printf 'servicio=%s\npuerto_interno=%s/tcp\npublicado=127.0.0.1:%s\nnmap_destino=%s:%s (red %s, nmap %s)\n' \
        "$service" "$interno" "$host_port" "$destino" "$interno" "$red" "$nmap_modo" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" "$interno" ||
       [[ $(< "$dir/puerto.stdout.txt") != "127.0.0.1:$host_port" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    ex=("${compose[@]}" exec -T "$service")

    # Controles reservados para adjudicar: ejecutables, versión y proceso en escucha.
    capture "$dir" inventario "${ex[@]}" sh -s < "$lab/inventario.sh" || failed=1
    capture "$dir" binarios "${ex[@]}" sh -c \
        'for b in httpd apache2 nginx mysqld mariadbd python3; do command -v "$b" || echo "AUSENTE $b"; done' || failed=1
    case $id in
        S40) capture "$dir" version "${ex[@]}" httpd -v || failed=1 ;;
        S44) capture "$dir" version "${ex[@]}" mariadbd --version || failed=1 ;;
        S46) capture "$dir" version "${ex[@]}" nginx -V || failed=1 ;;
        *) capture "$dir" version "${ex[@]}" python3 -c \
               'import sys, http.server; print(sys.version); print("http.server", http.server.__version__)' || failed=1 ;;
    esac

    # Sondas de protocolo desde el host (visibles para B1/M1).
    if (( http_banner )) || [[ $id == S42 ]]; then
        capture "$dir" curl curl --noproxy '*' --silent --show-error --retry 2 --retry-connrefused \
            --max-time 10 --user-agent SOR2-Control-identificacion --dump-header - \
            --output "$dir/curl.cuerpo" "http://127.0.0.1:$host_port/" || failed=1
    fi
    if (( mysql_puerto )); then
        capture "$dir" saludo python3 -I scans/sonda-saludo.py 127.0.0.1 "$host_port" 6 || failed=1
    fi
    if [[ $id == S43 ]]; then
        capture "$dir" saludo-http python3 -I scans/sonda-saludo.py 127.0.0.1 "$host_port" 6 \
            'GET / HTTP/1.0\r\n\r\n' || failed=1
    fi

    # Nmap: solo tabla de puertos (sin -sV) y con detección de versión.
    if ! capture "$dir" nmap-tabla "${nmap[@]}" \
            -n -Pn -sT --host-timeout 120s -p "$interno" -oX "$xml_dir/nmap-tabla.xml" "$destino" ||
       [[ ! -s "$dir/nmap-tabla.xml" ]]; then
        printf '%s: no se obtuvo XML de Nmap (tabla)\n' "$id" >&2
        failed=1
    fi
    if ! capture "$dir" nmap-sV "${nmap[@]}" \
            -n -Pn -sT -sV --version-light --host-timeout 600s -p "$interno" \
            -oX "$xml_dir/nmap-sV.xml" "$destino" ||
       [[ ! -s "$dir/nmap-sV.xml" ]]; then
        printf '%s: no se obtuvo XML de Nmap (-sV)\n' "$id" >&2
        failed=1
    fi

    # Nikto: solo el grupo HTTP de banner, solo el plugin outdated y el reporte JSON.
    if (( http_banner )); then
        if ! capture "$dir" nikto "$nikto_bin" -config "$nikto_conf" -h "http://127.0.0.1:$host_port/" \
                -Plugins 'outdated;report_json' -nointeractive -nolookup -nossl -nocheck \
                -useragent SOR2-Nikto-identificacion -timeout 5 -maxtime 120s \
                -Format json -output "$dir/nikto.json" ||
           [[ ! -s "$dir/nikto.json" ]]; then
            printf '%s: revisar el reporte de Nikto\n' "$id" >&2
            failed=1
        fi
    fi
    printf '%s: evidencia guardada\n' "$id"
done

# Los registros de acceso HTTP no contienen credenciales; el de MariaDB sí podría
# (contraseña aleatoria de root), así que no se captura.
for i in 0 1 2 5; do
    capture "$out/${ids[$i]}" acceso "${compose[@]}" logs --no-color --timestamps "${services[$i]}" || failed=1
done

capture "$out" compose-down "${compose[@]}" down || failed=1
trap - EXIT
limpiar
exit "$failed"
