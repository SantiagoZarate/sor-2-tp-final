#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"
source "$script_dir/lib/nikto-regla.bash"

raiz=$(cd -- "$1" && pwd)
nikto_dir=$(cd -- "${NIKTO_DIR:-$HOME/.local/share/nikto-2.6.1/program}" && pwd)
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
cd -- "$raiz"

runtime=$(mktemp -d)
trap 'limpiar_nikto_regla "$runtime"' EXIT
preparar_nikto_regla "$runtime" "$nikto_dir" "$out" 003012 /docs/

compose=(docker compose -p "sor2-$(basename -- "$out")" -f lab/listado-directorios/compose.yaml)
capture "$out" compose-version docker compose version
capture "$out" docker-version docker version
capture "$out" curl-version curl --version
capture "$out" compose-config "${compose[@]}" config
capture "$out" compose-up timeout 180s "${compose[@]}" up -d --wait --wait-timeout 40
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
mapfile -t imagenes < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"

services=(s14-nginx-listado s15-nginx-sin-listado s16-apache-listado s17-apache-sin-listado s18-python-listado s19-python-portada)
failed=0
for i in "${!services[@]}"; do
    service=${services[$i]}
    id="S$((14 + i))"
    port=$((18094 + i))
    internal=80
    if (( i >= 4 )); then
        internal=8080
    fi
    scope="http://127.0.0.1:$port"
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\npeticion=GET %s/docs/\nregla_nikto=003012\n' "$service" "$scope" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" "$internal" ||
       [[ $(< "$dir/puerto.stdout.txt") != "127.0.0.1:$port" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    exec_service=("${compose[@]}" exec -T "$service")
    if (( i < 2 )); then
        capture "$dir" nginx-config "${exec_service[@]}" nginx -T || failed=1
        root=/usr/share/nginx/html/docs
    elif (( i < 4 )); then
        apache_include='Include conf/extra/sor2-listado.conf'
        capture "$dir" apache-includes "${exec_service[@]}" httpd -c "$apache_include" -t -D DUMP_INCLUDES || failed=1
        capture "$dir" apache-modulos "${exec_service[@]}" httpd -c "$apache_include" -M || failed=1
        capture "$dir" apache-variante "${exec_service[@]}" cat /usr/local/apache2/conf/extra/sor2-listado.conf || failed=1
        root=/usr/local/apache2/htdocs/docs
    else
        capture "$dir" python-version "${exec_service[@]}" python --version || failed=1
        capture "$dir" python-proceso "${exec_service[@]}" python -B -c \
            'from pathlib import Path; print(Path("/proc/1/cmdline").read_bytes().rstrip(b"\0").split(b"\0"))' || failed=1
        root=/srv/sitio/docs
    fi
    capture "$dir" arbol "${exec_service[@]}" ls -la "$root" || failed=1

    # Un 403 es una respuesta válida del control HTTP; no usar --fail.
    if ! capture "$dir" curl curl --noproxy '*' --silent --show-error --retry 2 --retry-connrefused \
        --max-time 10 --user-agent SOR2-Control-listado --dump-header - --output "$dir/curl.cuerpo.html" "$scope/docs/"; then
        printf '%s: falló el control HTTP; se omite Nikto\n' "$id" >&2
        failed=1
        continue
    fi
    if ! capture "$dir" nikto timeout 40s perl "$nikto_dir/nikto.pl" -config "$runtime/nikto.conf" \
        -host "$scope/" -nocheck -nointeractive -nolookup -nossl \
        -Platform nix -Plugins 'tests;report_json' -useragent SOR2-Nikto-listado \
        -timeout 5 -Format json -output "$dir/nikto.json" || [[ ! -s "$dir/nikto.json" ]]; then
        printf '%s: revisar el reporte de Nikto\n' "$id" >&2
        failed=1
    fi
    capture "$dir" acceso "${compose[@]}" logs --no-color --timestamps "$service" || failed=1
    printf '%s: evidencia guardada\n' "$id"
done

capture "$out" compose-down "${compose[@]}" down || failed=1
exit "$failed"
