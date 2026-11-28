#!/usr/bin/env bash
# Tanda soft-404 con contenido dinámico (S36–S39). Portable a macOS (Bash 3.2, Homebrew) y a
# Debian (Bash 5): no usa mapfile; detecta `timeout`/`sha256sum`/`stat -c` de GNU y, si faltan,
# usa `perl alarm`/`shasum -a 256`/`stat -f`.
#
# Rutas de Nikto (variables de entorno, con valores por defecto según el sistema):
#   NIKTO_BIN        ejecutable o wrapper (por defecto, `nikto` del PATH)
#   NIKTO_EXECDIR    macOS: prefijo de Homebrew resuelto desde NIKTO_BIN;
#                    otros: $HOME/.local/share/nikto-2.6.1/program
#   NIKTO_PLUGINDIR  macOS: $NIKTO_EXECDIR/share/nikto/plugins;   otros: $NIKTO_EXECDIR/plugins
#   NIKTO_TEMPLATEDIR macOS: $NIKTO_EXECDIR/share/nikto/templates; otros: $NIKTO_EXECDIR/templates
#   NIKTO_DBDIR      macOS: /opt/homebrew/var/nikto/databases;     otros: $NIKTO_EXECDIR/databases
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Uso: bash %s <raíz-del-repo> <directorio-nuevo-de-evidencia>\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source "$script_dir/lib/evidencia.bash"

# Límite de tiempo: `timeout` de GNU si existe; si no, SIGALRM con perl (sobrevive a exec y
# termina el comando). En los dos casos el comando recibe SIGTERM o SIGALRM al vencer el plazo.
if command -v timeout > /dev/null 2>&1; then
    con_limite() {
        local segundos=$1
        shift
        timeout "${segundos}s" "$@"
    }
    limite_impl="timeout ($(command -v timeout))"
else
    con_limite() {
        local segundos=$1
        shift
        perl -e 'alarm shift @ARGV; exec @ARGV or die "exec: $!\n"' "$segundos" "$@"
    }
    limite_impl="perl alarm"
fi
if command -v sha256sum > /dev/null 2>&1; then
    sumas=(sha256sum)
else
    sumas=(shasum -a 256)
fi
if stat -c %n / > /dev/null 2>&1; then
    stat_impl="stat -c (GNU)"
else
    stat_impl="stat -f (BSD)"
fi
# Resumen de avisos por id: jq si existe; si no, el mismo cálculo y formato con python3.
avisos_por_id() {
    if command -v jq > /dev/null 2>&1; then
        jq -r '[.[].vulnerabilities[]] | group_by(.id) | map("\(length)\t\(.[0].id)\t\(.[0].msg)") | .[]' "$1"
    else
        python3 -I -c '
import json, sys
from itertools import groupby
avisos = sorted((v for h in json.load(open(sys.argv[1])) for v in h["vulnerabilities"]), key=lambda v: v["id"])
for i, g in groupby(avisos, key=lambda v: v["id"]):
    g = list(g)
    print(len(g), i, g[0]["msg"], sep="\t")
' "$1"
    fi
}

raiz=$(cd -- "$1" && pwd)
nikto_bin=${NIKTO_BIN:-$(command -v nikto)}
if [[ $(uname -s) == Darwin ]]; then
    nikto_exec=$(cd -- "${NIKTO_EXECDIR:-$(dirname -- "$(python3 -I -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$nikto_bin")")/..}" && pwd)
    nikto_plugins=${NIKTO_PLUGINDIR:-$nikto_exec/share/nikto/plugins}
    nikto_templates=${NIKTO_TEMPLATEDIR:-$nikto_exec/share/nikto/templates}
    nikto_db=$(cd -- "${NIKTO_DBDIR:-/opt/homebrew/var/nikto/databases}" && pwd)
else
    nikto_exec=$(cd -- "${NIKTO_EXECDIR:-$HOME/.local/share/nikto-2.6.1/program}" && pwd)
    nikto_plugins=${NIKTO_PLUGINDIR:-$nikto_exec/plugins}
    nikto_templates=${NIKTO_TEMPLATEDIR:-$nikto_exec/templates}
    nikto_db=$(cd -- "${NIKTO_DBDIR:-$nikto_exec/databases}" && pwd)
fi
nikto_plugins=$(cd -- "$nikto_plugins" && pwd)
nikto_templates=$(cd -- "$nikto_templates" && pwd)
tuning=${SOR2_TUNING:-2}
agente_nikto=SOR2-Nikto-soft404
agente_control=SOR2-Control-soft404
mkdir -- "$2"
out=$(cd -- "$2" && pwd)
cd -- "$raiz"

runtime=$(mktemp -d)
cat > "$runtime/nikto.conf" <<EOF
EXECDIR=$nikto_exec
PLUGINDIR=$nikto_plugins
DBDIR=$nikto_db
TEMPLATEDIR=$nikto_templates
DEFAULTHTTPVER=1.1
CHECKMETHODS=GET
UPDATES=no
FAILURES=20
@@DEFAULT=tests;report_json
EOF
cp -- "$runtime/nikto.conf" "$out/nikto.conf.txt"
trap 'rm -f -- "$runtime/nikto.conf"; rmdir -- "$runtime"' EXIT

printf 'nikto=%s\nnikto_exec=%s\nnikto_plugins=%s\nnikto_templates=%s\nnikto_db=%s\ntuning=%s\nplugins=tests;report_json\nplatform=nix\nagente_nikto=%s\nagente_control=%s\n' \
    "$nikto_bin" "$nikto_exec" "$nikto_plugins" "$nikto_templates" "$nikto_db" "$tuning" "$agente_nikto" "$agente_control" > "$out/alcance.txt"
printf 'sistema=%s\nbash=%s\nlimite=%s\nsha256=%s\nstat=%s\n' \
    "$(uname -srm)" "$BASH_VERSION" "$limite_impl" "${sumas[*]}" "$stat_impl" > "$out/entorno.txt"
capture "$out" nikto-version "$nikto_bin" -config "$runtime/nikto.conf" -nocheck -Version
insumos=("$nikto_bin")
[[ -f $nikto_exec/nikto.pl ]] && insumos+=("$nikto_exec/nikto.pl")
capture "$out" insumos "${sumas[@]}" "${insumos[@]}" "$nikto_db/db_tests" "$nikto_db/db_404_strings" \
    "$nikto_plugins/nikto_core.plugin" "$nikto_plugins/nikto_tests.plugin" \
    "$nikto_plugins/nikto_report_json.plugin" "$nikto_plugins/LW2.pm" \
    "$script_dir/lib/control-soft404.py"
# Pruebas de la base nativa que entran en el alcance de -Tuning (la letra aparece en el campo 3).
capture "$out" pruebas-en-alcance awk -F'","' -v "t=$tuning" '
    /^"/ && index($3, t) { total++; if ($6 == "CODE:200") solo200++ }
    END { printf "tuning=%s pruebas=%d solo_CODE200=%d\n", t, total, solo200 }
' "$nikto_db/db_tests"
capture "$out" perl-version perl -v
capture "$out" python-version python3 --version
capture "$out" compose-version docker compose version
capture "$out" docker-version docker version
capture "$out" curl-version curl --version

compose=(docker compose -p "sor2-$(basename -- "$out")" -f lab/soft404-dinamico/compose.yaml)
capture "$out" compose-config "${compose[@]}" config
trap 'capture "$out" compose-down "${compose[@]}" down || true; rm -f -- "$runtime/nikto.conf"; rmdir -- "$runtime"' EXIT
capture "$out" compose-up con_limite 180 "${compose[@]}" up -d --wait --wait-timeout 40
capture "$out" compose-ps "${compose[@]}" ps --all
capture "$out" imagenes "${compose[@]}" config --images
imagenes=()
while IFS= read -r imagen; do imagenes+=("$imagen"); done < "$out/imagenes.stdout.txt"
capture "$out" digests docker image inspect --format '{{.Id}} {{join .RepoDigests " "}} {{.Os}}/{{.Architecture}}' "${imagenes[@]}"

services=(s36-nginx-token s37-nginx-estatica s38-python-catchall s39-python-404)
tipos=(portada recurso-data recurso-uploads ausente-1 ausente-2)
rutas=(/ /data/readme.txt /uploads/readme.txt /sor2-ausente-control-1.txt /sor2-ausente-control-2.txt)
failed=0

for i in "${!services[@]}"; do
    service=${services[$i]}
    id="S$((36 + i))"
    port=$((18136 + i))
    host="127.0.0.1:$port"
    scope="http://$host"
    dir="$out/$id"
    mkdir -- "$dir"
    if (( i < 2 )); then
        interno=80
        root=/usr/share/nginx/html
    else
        interno=8080
        root=/srv/sitio
    fi
    printf 'servicio=%s\nalcance=%s/\nnikto=-Tuning %s -Plugins tests;report_json\n' "$service" "$scope" "$tuning" > "$dir/escenario.txt"

    if ! capture "$dir" puerto "${compose[@]}" port "$service" "$interno" ||
       [[ $(< "$dir/puerto.stdout.txt") != "$host" ]]; then
        printf '%s: publicación inesperada; no se consulta el puerto\n' "$id" >&2
        failed=1
        continue
    fi
    exec_service=("${compose[@]}" exec -T "$service")
    if (( i < 2 )); then
        capture "$dir" nginx-config "${exec_service[@]}" nginx -T || failed=1
    else
        capture "$dir" app-config "${exec_service[@]}" sh -eu -c \
            'printf "SOR2_MODO=%s\nSOR2_RAIZ=%s\n" "$SOR2_MODO" "${SOR2_RAIZ:-/srv/sitio (por omisión)}"; sha256sum /opt/sor2/app.py' || failed=1
    fi
    capture "$dir" arbol "${exec_service[@]}" ls -laR "$root" || failed=1
    capture "$dir" archivos "${exec_service[@]}" find "$root" -type f -exec sha256sum {} + || failed=1

    controles_ok=1
    for j in "${!rutas[@]}"; do
        tipo=${tipos[$j]}
        if ! capture "$dir" "curl-$tipo" curl --noproxy '*' --silent --show-error \
            --retry 2 --retry-connrefused --max-time 10 --user-agent "$agente_control" \
            --dump-header - --output "$dir/curl-$tipo.cuerpo" "$scope${rutas[$j]}"; then
            controles_ok=0
            failed=1
        fi
    done
    if (( ! controles_ok )); then
        printf '%s: falló un control HTTP; se omite Nikto\n' "$id" >&2
        continue
    fi

    if ! capture "$dir" nikto con_limite 900 "$nikto_bin" -config "$runtime/nikto.conf" \
        -host "$scope/" -Add-header "Host: $host" -nocheck -nointeractive -nolookup -nossl \
        -Platform nix -Plugins 'tests;report_json' -Tuning "$tuning" -useragent "$agente_nikto" \
        -timeout 5 -Format json -output "$dir/nikto.json" ||
        [[ ! -s "$dir/nikto.json" ]] || grep -Eq '"id"[[:space:]]*:[[:space:]]*"FAIL"' "$dir/nikto.json"; then
        printf '%s: revisar el reporte de Nikto\n' "$id" >&2
        failed=1
    fi
    if [[ -s "$dir/nikto.json" ]]; then
        capture "$dir" avisos-por-id avisos_por_id "$dir/nikto.json" || failed=1
        capture "$dir" control-avisos python3 -I "$script_dir/lib/control-soft404.py" "$scope" \
            "$dir/nikto.json" "$dir/control-cuerpos" "$agente_control" || failed=1
    fi
    capture "$dir" acceso "${compose[@]}" logs --no-color --timestamps "$service" || failed=1
    # Cobertura: solicitudes de Nikto por estado y por archivo que resolvió el servidor.
    capture "$dir" cobertura awk -v "agente=agente=\"$agente_nikto\"" '
        index($0, agente) {
            n++
            if (match($0, /" [0-9][0-9][0-9] /)) estado[substr($0, RSTART + 2, 3)]++
            if (match($0, /archivo="[^"]*"/)) archivo[substr($0, RSTART + 9, RLENGTH - 10)]++
        }
        END {
            printf "solicitudes_nikto=%d\n", n
            for (e in estado) printf "estado %s %d\n", e, estado[e]
            for (a in archivo) printf "archivo %s %d\n", a, archivo[a]
            if (!n) exit 1
        }
    ' "$dir/acceso.stdout.txt" || failed=1
    printf '%s: evidencia guardada\n' "$id"
done

capture "$out" compose-down "${compose[@]}" down || failed=1
trap 'rm -f -- "$runtime/nikto.conf"; rmdir -- "$runtime"' EXIT
exit "$failed"
