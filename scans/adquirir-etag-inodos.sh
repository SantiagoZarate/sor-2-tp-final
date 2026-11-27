#!/usr/bin/env bash
# Adquisición de la tanda «ETag que filtra inodos» (S32-S35, Nikto 999984).
# Compatible con el Bash 3.2 de macOS: sin mapfile ni timeout de coreutils.
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"

raiz=$(cd -- "$1" && pwd)
nikto_bin=${NIKTO_BIN:-$(command -v nikto)}
nikto_conf=${NIKTO_CONF:-/opt/homebrew/etc/nikto.conf}
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
cd -- "$raiz"

# Límite de tiempo portátil: perl alarm + exec conserva el código de retorno.
limite() {
    local segundos=$1
    shift
    perl -e 'alarm shift @ARGV; exec @ARGV or die "exec: $!\n"' "$segundos" "$@"
}

plugin_dir=$(awk -F= '$1 == "PLUGINDIR" { sub(/[[:space:]]*#.*/, "", $2); print $2 }' "$nikto_conf")
compose=(docker compose -p "sor2-$(basename -- "$out")" -f lab/etag-inodos/compose.yaml)

printf 'herramienta=Nikto (%s) con -config %s\nplugins=headers;report_json\nregla=999984 (nikto_headers.plugin, hook postfetch)\nalcance=http://127.0.0.1:18132-18135/ (S32-S35)\n' \
    "$nikto_bin" "$nikto_conf" > "$out/adquisicion.txt"
capture "$out" nikto-version "$nikto_bin" -config "$nikto_conf" -nocheck -Version
capture "$out" nikto-plugins "$nikto_bin" -config "$nikto_conf" -nocheck -list-plugins
cp -- "$nikto_conf" "$out/nikto.conf.txt"
capture "$out" insumos sha256sum "$nikto_bin" "$nikto_conf" "$plugin_dir/nikto_headers.plugin" \
    "$plugin_dir/nikto_core.plugin" "$plugin_dir/nikto_report_json.plugin" \
    lab/etag-inodos/compose.yaml lab/etag-inodos/apache/* lab/etag-inodos/app/*
capture "$out" regla-etag sed -n '/look for inode in etag header/,/^    if (defined \$response->{.link.}/p' \
    "$plugin_dir/nikto_headers.plugin"
capture "$out" compose-version docker compose version
capture "$out" docker-version docker version
capture "$out" curl-version curl --version
capture "$out" compose-config "${compose[@]}" config
# Inodos del lado del anfitrión (macOS); sirven solo para la advertencia sobre montajes.
capture "$out" stat-anfitrion stat -f 'archivo=%N inodo=%i tamano=%z mtime=%m' \
    lab/etag-inodos/apache/index.html lab/etag-inodos/app/index.html
trap 'capture "$out" compose-down "${compose[@]}" down || true' EXIT
capture "$out" compose-up limite 180 "${compose[@]}" up -d --wait --wait-timeout 40
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
imagenes=()
while IFS= read -r imagen; do
    imagenes+=("$imagen")
done < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"

services=(s32-apache-inodo s33-apache-predeterminado s34-app-compilacion s35-app-inodo)
puertos_internos=(80 80 8080 8080)
archivos=(/usr/local/apache2/htdocs/index.html /usr/local/apache2/htdocs/index.html /srv/sitio/index.html /srv/sitio/index.html)
failed=0

for i in 0 1 2 3; do
    service=${services[$i]}
    id="S$((32 + i))"
    port=$((18132 + i))
    host="127.0.0.1:$port"
    scope="http://$host"
    archivo=${archivos[$i]}
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\nalcance=%s/\narchivo_servido=%s\nplugins_nikto=headers;report_json\nregla_nikto=999984\n' \
        "$service" "$scope" "$archivo" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" "${puertos_internos[$i]}" ||
       [[ $(< "$dir/puerto.stdout.txt") != "$host" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    exec_service=("${compose[@]}" exec -T "$service")
    if (( i < 2 )); then
        capture "$dir" apache-includes "${exec_service[@]}" httpd -c 'Include conf/extra/sor2-registro.conf' \
            -c 'Include conf/extra/sor2-etag.conf' -t -D DUMP_INCLUDES || failed=1
        capture "$dir" apache-variante "${exec_service[@]}" cat /usr/local/apache2/conf/extra/sor2-etag.conf || failed=1
        capture "$dir" apache-modulos "${exec_service[@]}" httpd -M || failed=1
    else
        capture "$dir" app-entorno "${exec_service[@]}" sh -c \
            'printf "ETAG_ESQUEMA=%s\nAPP_COMPILACION=%s\n" "$ETAG_ESQUEMA" "${APP_COMPILACION-}"' || failed=1
        capture "$dir" app-codigo "${exec_service[@]}" sha256sum /opt/app/servidor.py || failed=1
    fi
    capture "$dir" montaje "${exec_service[@]}" sh -c 'grep -F " $1 " /proc/mounts' sh "$archivo" || failed=1
    capture "$dir" stat-antes "${exec_service[@]}" stat -c 'archivo=%n inodo=%i tamano=%s mtime=%Y mtime_legible=%y dispositivo=%d' "$archivo" || failed=1

    controles_ok=1
    for ruta in / /index.html; do
        nombre=curl-raiz
        [[ $ruta == / ]] || nombre=curl-index
        if ! capture "$dir" "$nombre" curl --noproxy '*' --silent --show-error --head \
            --retry 2 --retry-connrefused --max-time 10 --user-agent SOR2-Control-etag "$scope$ruta"; then
            controles_ok=0
            failed=1
        fi
    done
    if (( controles_ok )); then
        if ! capture "$dir" nikto limite 120 "$nikto_bin" -config "$nikto_conf" \
            -host "$scope/" -nocheck -nointeractive -nolookup -nossl \
            -Platform nix -Plugins 'headers;report_json' -useragent SOR2-Nikto-etag \
            -timeout 5 -Format json -output "$dir/nikto.json" ||
            [[ ! -s "$dir/nikto.json" ]]; then
            printf '%s: revisar el reporte de Nikto\n' "$id" >&2
            failed=1
        fi
    else
        printf '%s: falló un control HTTP; se omite Nikto\n' "$id" >&2
    fi
    capture "$dir" stat-despues "${exec_service[@]}" stat -c 'archivo=%n inodo=%i tamano=%s mtime=%Y mtime_legible=%y dispositivo=%d' "$archivo" || failed=1
    capture "$dir" acceso "${compose[@]}" logs --no-color --timestamps "$service" || failed=1
    # Peticiones de Nikto que recibieron ETag (candidatas a disparar 999984).
    capture "$dir" cobertura awk '
        index($0, "agente=\"SOR2-Nikto-etag\"") && $0 !~ /etag=-$/ && $0 !~ /etag=$/ {
            print
            peticiones++
        }
        END { printf "peticiones_nikto_con_etag=%d\n", peticiones }
    ' "$dir/acceso.stdout.txt" || failed=1
    printf '%s: evidencia guardada\n' "$id"
done

capture "$out" compose-down "${compose[@]}" down || failed=1
trap - EXIT
exit "$failed"
