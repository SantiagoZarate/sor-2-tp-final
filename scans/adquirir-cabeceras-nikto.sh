#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <directorio-que-contiene-compose.yaml> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
compose_dir=$(cd -- "$1" && pwd)
nikto_dir="${NIKTO_DIR:-$HOME/.local/share/nikto-2.6.1/program}"
nikto_dir=$(cd -- "$nikto_dir" && pwd)
mkdir -- "$2"
out=$(cd -- "$2" && pwd)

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

# Directorio privado de plugins: no se carga ni se modifica el módulo headers.
runtime=$(mktemp -d)
trap 'rm -f -- "$runtime/plugins/nikto_core.plugin" "$runtime/plugins/LW2.pm" "$runtime/plugins/nikto_report_json.plugin" "$runtime/plugins/nikto_sor2_cabeceras.plugin" "$runtime/nikto.conf"; rmdir -- "$runtime/plugins" "$runtime"' EXIT
mkdir -- "$runtime/plugins"
for file in nikto_core.plugin LW2.pm nikto_report_json.plugin; do
    ln -s -- "$nikto_dir/plugins/$file" "$runtime/plugins/$file"
done
cp -- "$script_dir/nikto_sor2_cabeceras.plugin" "$runtime/plugins/"
cat > "$runtime/nikto.conf" <<EOF
EXECDIR=$nikto_dir
PLUGINDIR=$runtime/plugins
DBDIR=$nikto_dir/databases
TEMPLATEDIR=$nikto_dir/templates
CHECKMETHODS=GET
@@DEFAULT=sor2_cabeceras;report_json
EOF
cp -- "$runtime/nikto.conf" "$out/nikto.conf.txt"
cd -- "$compose_dir"
capture "$out" compose docker compose ps
capture "$out" nikto-version perl "$nikto_dir/nikto.pl" -config "$runtime/nikto.conf" -nocheck -Version
capture "$out" insumos sha256sum "$nikto_dir/nikto.pl" "$nikto_dir/plugins/nikto_core.plugin" "$nikto_dir/databases/db_headers_suggested" "$script_dir/nikto_sor2_cabeceras.plugin"

services=(s01-xcto-ausente s02-xcto-presente s03-referrer-ausente s04-referrer-presente s05-csp-ausente s06-csp-presente)
failed=0
for i in "${!services[@]}"; do
    service=${services[$i]}
    printf -v id 'S%02d' "$((i + 1))"
    port=$((18081 + i))
    dir="$out/$id"
    mkdir -- "$dir"
    printf 'servicio=%s\norigen=http://127.0.0.1:%s/\n' "$service" "$port" > "$dir/escenario.txt"

    if ! capture "$dir" puerto docker compose port "$service" 80 ||
       [[ $(< "$dir/puerto.stdout.txt") != "127.0.0.1:$port" ]] ||
       ! capture "$dir" nginx docker compose exec -T "$service" nginx -T ||
       ! capture "$dir" curl curl --noproxy '*' --fail --silent --show-error --max-time 10 --dump-header - --output /dev/null "http://127.0.0.1:$port/"; then
        printf '%s: falló el control previo; revisar la evidencia\n' "$id" >&2
        failed=1
        continue
    fi
    if ! capture "$dir" nikto perl "$nikto_dir/nikto.pl" -config "$runtime/nikto.conf" \
        -host "http://127.0.0.1:$port/" -nocheck -nointeractive -nolookup -nossl \
        -Platform nix -Plugins 'sor2_cabeceras;report_json' \
        -timeout 5 -Format json -output "$dir/nikto.json" ||
       [[ ! -s "$dir/nikto.json" ]]; then
        printf '%s: falló Nikto; revisar la evidencia\n' "$id" >&2
        failed=1
    else
        printf '%s: adquisición guardada\n' "$id"
    fi
done

exit "$failed"
