#!/usr/bin/env bash
# Demostración en vivo del par S28/S29 para las capturas del informe (sección 6.4).
#
# Uso: scans/capturar-par-metodos.sh <raíz con lab/ y scans/lib/> <directorio de evidencia nuevo>
#
# Muestra cada comando y su salida en la terminal, para sacar las capturas, y además guarda
# comando, stdout, stderr y código de retorno de cada uno en <evidencia>/S28 y <evidencia>/S29
# (regla de evidencia del README). Levanta solo los servicios de S28 y S29 con un proyecto Compose propio y los baja al
# terminar. Nikto se toma de NIKTO_PROGRAM (por defecto ~/.local/share/nikto-2.6.1/program).
set -euo pipefail

if (( $# != 2 )); then
    printf 'uso: %s <raíz> <directorio de evidencia nuevo>\n' "$0" >&2
    exit 2
fi
raiz=$(cd -- "$1" && pwd)
out=$2
if [[ -e $out ]]; then
    printf '%s ya existe: no se sobrescriben corridas anteriores\n' "$out" >&2
    exit 1
fi
mkdir -p -- "$out/S28" "$out/S29"
out=$(cd -- "$out" && pwd)

# shellcheck source=lib/evidencia.bash
source "$raiz/scans/lib/evidencia.bash"

nikto_program=${NIKTO_PROGRAM:-$HOME/.local/share/nikto-2.6.1/program}
nikto_docs=$(cd -- "$nikto_program/../documentation" && pwd)
cat > "$out/nikto.conf.txt" <<EOF
EXECDIR=$nikto_program
PLUGINDIR=$nikto_program/plugins
DBDIR=$nikto_program/databases
TEMPLATEDIR=$nikto_program/templates
DOCDIR=$nikto_docs
NIKTODTD=templates/nikto.dtd
DEFAULTHTTPVER=1.1
UPDATES=no
CHECKMETHODS=GET
FAILURES=20
LW_SSL_ENGINE=auto
@@DEFAULT=httpoptions
EOF

proyecto=sor2-captura-$(date -u +%Y%m%d%H%M%S)
compose=(docker compose -p "$proyecto" -f "$raiz/lab/metodos-http/compose.yaml")

negrita=$'\033[1m'; normal=$'\033[0m'
titulo() { printf '\n%s===== %s =====%s\n' "$negrita" "$1" "$normal"; }

# Muestra el comando, lo ejecuta con capture y muestra su salida.
mostrar() {
    local dir=$1 nombre=$2
    shift 2
    printf '\n%s$' "$negrita"; printf ' %q' "$@"; printf '%s\n' "$normal"
    capture "$dir" "$nombre" "$@" || true
    cat -- "$dir/$nombre.stdout.txt"
    cat -- "$dir/$nombre.stderr.txt" >&2
}

bajar() { capture "$out" compose-down "${compose[@]}" down -v >/dev/null 2>&1 || true; }
trap bajar EXIT

capture "$out" sistema uname -a || true
capture "$out" docker-version docker version || true
capture "$out" nikto-version perl "$nikto_program/nikto.pl" -config "$out/nikto.conf.txt" -nocheck -Version || true
capture "$out" compose-up "${compose[@]}" up -d s28-nginx-escritura s29-nginx-solo-anuncio

for puerto in 18128 18129; do
    for _ in $(seq 30); do
        curl --noproxy '*' -s -o /dev/null "http://127.0.0.1:$puerto/" && break
        sleep 1
    done
done

declare -A servicio=([S28]=s28-nginx-escritura [S29]=s29-nginx-solo-anuncio)
declare -A puerto=([S28]=18128 [S29]=18129)

titulo "1. Lo que reporta el escáner (Nikto 2.6.1)"
for s in S28 S29; do
    mostrar "$out/$s" nikto perl "$nikto_program/nikto.pl" -config "$out/nikto.conf.txt" \
        -host "http://127.0.0.1:${puerto[$s]}/" -nocheck -nointeractive -nolookup -nossl \
        -Plugins httpoptions -timeout 5
done

titulo "2. Control externo: lo que se anuncia (OPTIONS)"
for s in S28 S29; do
    mostrar "$out/$s" options curl --noproxy '*' -s -i -X OPTIONS "http://127.0.0.1:${puerto[$s]}/"
done

titulo "3. Control externo: lo que realmente pasa (PUT)"
for s in S28 S29; do
    mostrar "$out/$s" put curl --noproxy '*' -s -o /dev/null -w 'HTTP %{http_code}\n' \
        -X PUT --data-binary "captura del informe $s" "http://127.0.0.1:${puerto[$s]}/captura-$s.txt"
done

titulo "4. Control interno: ¿se escribió el archivo en el disco del contenedor?"
for s in S28 S29; do
    mostrar "$out/$s" docroot "${compose[@]}" exec -T "${servicio[$s]}" ls -la /usr/share/nginx/html
done

printf '\nEvidencia guardada en %s\n' "$out"
