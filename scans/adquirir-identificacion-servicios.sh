#!/usr/bin/env bash
# Adquisición S40–S44: identificación de servicio, producto y versión.
# Compatible con Bash 3.2 (macOS). Nmap corre en contenedor dentro de la red del
# proyecto Compose; Nikto corre en el host contra 127.0.0.1.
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

lab=lab/identificacion-servicios
proyecto="sor2-$(basename -- "$out")"
compose=(docker compose -p "$proyecto" -f "$lab/compose.yaml")
red="${proyecto}_default"
nmap_imagen=${NMAP_IMAGEN:-instrumentisto/nmap:latest}
nikto_bin=$(command -v nikto)
nikto_conf=${NIKTO_CONF:-/opt/homebrew/etc/nikto.conf}
nikto_db=${NIKTO_DB:-/opt/homebrew/var/nikto/databases}
nikto_plugins=${NIKTO_PLUGINS:-/opt/homebrew/Cellar/nikto/2.6.1_1/share/nikto/plugins}

# Evidencia de toda la corrida.
capture "$out" docker-version docker version
capture "$out" compose-version docker compose version
capture "$out" curl-version curl --version
capture "$out" python-host-version python3 -VV
capture "$out" nikto-version "$nikto_bin" -Version
capture "$out" nikto-insumos sha256sum "$nikto_bin" "$nikto_conf" "$nikto_db/db_outdated" \
    "$nikto_plugins/nikto_core.plugin" "$nikto_plugins/nikto_outdated.plugin" \
    "$nikto_plugins/nikto_report_json.plugin" "$nikto_plugins/LW2.pm"
capture "$out" nikto-regla-outdated grep -n -E '^"600050",|^"600720",|^"600652",' "$nikto_db/db_outdated"
capture "$out" nmap-imagen docker image inspect "$nmap_imagen" \
    --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}} {{.Created}}'
nmap_ref=$(awk '{ print $2 }' "$out/nmap-imagen.stdout.txt")
[[ $nmap_ref == *@sha256:* ]]
printf 'imagen_nmap=%s\n' "$nmap_ref" > "$out/nmap-imagen-fijada.txt"
capture "$out" nmap-version docker run --rm "$nmap_ref" --version
capture "$out" nmap-datos docker run --rm --entrypoint sh "$nmap_ref" -c '
    sha256sum /usr/share/nmap/nmap-services /usr/share/nmap/nmap-service-probes
    awk "\$2 == \"80/tcp\" || \$2 == \"3306/tcp\"" /usr/share/nmap/nmap-services'
capture "$out" compose-config "${compose[@]}" config
trap 'capture "$out" compose-down "${compose[@]}" down || true' EXIT
capture "$out" compose-up "${compose[@]}" up -d --wait --wait-timeout 90
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
imagenes=()
while IFS= read -r imagen; do imagenes+=("$imagen"); done < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect \
    --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"
capture "$out" red docker network inspect "$red" \
    --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}} {{end}}{{range .Containers}}{{.Name}}={{.IPv4Address}} {{end}}'

services=(s40-apache-real s41-apache-falso s42-http-en-3306 s43-mudo-en-3306 s44-mariadb-en-3306)
failed=0

for i in 0 1 2 3 4; do
    service=${services[$i]}
    id="S$((40 + i))"
    host_port=$((18140 + i))
    if (( i < 2 )); then interno=80; else interno=3306; fi
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\npuerto_interno=%s/tcp\npublicado=127.0.0.1:%s\nnmap_destino=%s:%s (red %s)\n' \
        "$service" "$interno" "$host_port" "$service" "$interno" "$red" > "$dir/escenario.txt"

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
    case $i in
        0) capture "$dir" version "${ex[@]}" httpd -v || failed=1 ;;
        4) capture "$dir" version "${ex[@]}" mariadbd --version || failed=1 ;;
        *) capture "$dir" version "${ex[@]}" python3 -c \
               'import sys, http.server; print(sys.version); print("http.server", http.server.__version__)' || failed=1 ;;
    esac

    # Sondas de protocolo desde el host (visibles para B1/M1).
    if (( i < 3 )); then
        capture "$dir" curl curl --noproxy '*' --silent --show-error --retry 2 --retry-connrefused \
            --max-time 10 --user-agent SOR2-Control-identificacion --dump-header - \
            --output "$dir/curl.cuerpo" "http://127.0.0.1:$host_port/" || failed=1
    fi
    if (( i >= 2 )); then
        capture "$dir" saludo python3 -I scans/sonda-saludo.py 127.0.0.1 "$host_port" 6 || failed=1
    fi
    if (( i == 3 )); then
        capture "$dir" saludo-http python3 -I scans/sonda-saludo.py 127.0.0.1 "$host_port" 6 \
            'GET / HTTP/1.0\r\n\r\n' || failed=1
    fi

    # Nmap: solo tabla de puertos (sin -sV) y con detección de versión.
    if ! capture "$dir" nmap-tabla docker run --rm --network "$red" -v "$dir:/out" "$nmap_ref" \
            -n -Pn -sT --host-timeout 120s -p "$interno" -oX /out/nmap-tabla.xml "$service" ||
       [[ ! -s "$dir/nmap-tabla.xml" ]]; then
        printf '%s: no se obtuvo XML de Nmap (tabla)\n' "$id" >&2
        failed=1
    fi
    if ! capture "$dir" nmap-sV docker run --rm --network "$red" -v "$dir:/out" "$nmap_ref" \
            -n -Pn -sT -sV --version-light --host-timeout 600s -p "$interno" \
            -oX /out/nmap-sV.xml "$service" ||
       [[ ! -s "$dir/nmap-sV.xml" ]]; then
        printf '%s: no se obtuvo XML de Nmap (-sV)\n' "$id" >&2
        failed=1
    fi

    # Nikto: solo el grupo HTTP de banner, solo el plugin outdated y el reporte JSON.
    if (( i < 2 )); then
        if ! capture "$dir" nikto "$nikto_bin" -h "http://127.0.0.1:$host_port/" \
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
for i in 0 1 2; do
    capture "$out/S$((40 + i))" acceso "${compose[@]}" logs --no-color --timestamps "${services[$i]}" || failed=1
done

capture "$out" compose-down "${compose[@]}" down || failed=1
trap - EXIT
exit "$failed"
