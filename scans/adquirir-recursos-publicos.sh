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
preparar_nikto_regla "$runtime" "$nikto_dir" "$out" 007302 /README.md

compose=(docker compose -p "sor2-$(basename -- "$out")" -f lab/recursos-publicos/compose.yaml)
capture "$out" compose-version docker compose version
capture "$out" docker-version docker version
capture "$out" curl-version curl --version
capture "$out" compose-config "${compose[@]}" config
trap 'capture "$out" compose-down "${compose[@]}" down || true; limpiar_nikto_regla "$runtime"' EXIT
capture "$out" compose-up timeout 180s "${compose[@]}" up -d --wait --wait-timeout 40
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
mapfile -t imagenes < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"

services=(s20-nginx-readme s21-nginx-fallback s22-nginx-404 s23-apache-readme s24-apache-fallback s25-apache-404)
tipos=(recurso portada ausente)
rutas=(/README.md / /no-existe-sor2.md)
failed=0

for i in "${!services[@]}"; do
    service=${services[$i]}
    id="S$((20 + i))"
    port=$((18100 + i))
    host="127.0.0.1:$port"
    scope="http://$host"
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\npeticion=GET %s/README.md\nregla_nikto=007302\n' "$service" "$scope" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" 80 ||
       [[ $(< "$dir/puerto.stdout.txt") != "$host" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    exec_service=("${compose[@]}" exec -T "$service")
    if (( i < 3 )); then
        capture "$dir" nginx-config "${exec_service[@]}" nginx -T || failed=1
        root=/usr/share/nginx/html
    else
        registro='Include conf/extra/sor2-registro.conf'
        variante='Include conf/extra/sor2-recurso.conf'
        capture "$dir" apache-includes "${exec_service[@]}" httpd -c "$registro" -c "$variante" -t -D DUMP_INCLUDES || failed=1
        capture "$dir" apache-variante "${exec_service[@]}" cat /usr/local/apache2/conf/extra/sor2-recurso.conf || failed=1
        root=/usr/local/apache2/htdocs
    fi
    capture "$dir" arbol "${exec_service[@]}" ls -la "$root" || failed=1
    capture "$dir" archivos "${exec_service[@]}" sh -eu -c '
        for nombre in index.html README.md no-existe-sor2.md; do
            archivo="$1/$nombre"
            if [ -f "$archivo" ]; then
                sha256sum "$archivo"
            else
                printf "AUSENTE %s\n" "$archivo"
            fi
        done
    ' sh "$root" || failed=1

    controles_ok=1
    for j in "${!rutas[@]}"; do
        tipo=${tipos[$j]}
        if ! capture "$dir" "curl-$tipo" curl --noproxy '*' --silent --show-error \
            --retry 2 --retry-connrefused --max-time 10 --user-agent SOR2-Control-recursos \
            --dump-header - --output "$dir/curl-$tipo.cuerpo" "$scope${rutas[$j]}"; then
            controles_ok=0
            failed=1
        fi
    done
    if (( controles_ok )); then
        if ! capture "$dir" nikto timeout 40s perl "$nikto_dir/nikto.pl" -config "$runtime/nikto.conf" \
            -host "$scope/" -Add-header "Host: $host" -nocheck -nointeractive -nolookup -nossl \
            -Platform nix -Plugins 'tests;report_json' -useragent SOR2-Nikto-recursos \
            -timeout 5 -Format json -output "$dir/nikto.json" ||
            [[ ! -s "$dir/nikto.json" ]] || grep -Eq '"id"[[:space:]]*:[[:space:]]*"FAIL"' "$dir/nikto.json"; then
            printf '%s: revisar el reporte de Nikto\n' "$id" >&2
            failed=1
        fi
    else
        printf '%s: falló un control HTTP; se omite Nikto\n' "$id" >&2
    fi
    capture "$dir" acceso "${compose[@]}" logs --no-color --timestamps "$service" || failed=1
    if ! capture "$dir" cobertura awk -v "host=$host" '
        index($0, "\"GET /README.md HTTP/1.1\"") && index($0, "host=\"" host "\" agente=\"SOR2-Nikto-recursos\"") {
            print
            peticiones++
        }
        END { if (!peticiones) exit 1 }
    ' "$dir/acceso.stdout.txt"; then
        printf '%s: no se acreditó cobertura de la regla\n' "$id" >&2
        failed=1
    fi
    printf '%s: evidencia guardada\n' "$id"
done

capture "$out" compose-down "${compose[@]}" down || failed=1
trap 'limpiar_nikto_regla "$runtime"' EXIT
exit "$failed"
