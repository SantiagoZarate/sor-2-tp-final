#!/usr/bin/env bash
set -euo pipefail
umask 077

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cert_dir="${1:-"$script_dir/certs"}"
cert="$cert_dir/localhost.crt"
key="$cert_dir/localhost.key"

if [[ -e "$cert_dir" || -L "$cert_dir" ]]; then
    if [[ ! -L "$cert_dir" && -f "$cert" && -s "$cert" && ! -L "$cert" \
        && -f "$key" && -s "$key" && ! -L "$key" ]]; then
        printf 'Se conserva el certificado existente: %s\n' "$cert"
        exit 0
    fi
    printf 'Directorio existente sin un par completo de archivos: %s. No se modificó.\n' "$cert_dir" >&2
    exit 1
fi

if ! command -v openssl >/dev/null; then
    printf 'Instalá openssl en Debian antes de generar el certificado.\n' >&2
    exit 1
fi

# mkdir falla si otra ejecución ya reservó el directorio.
mkdir -- "$cert_dir"
tmp_dir="$(mktemp -d "$cert_dir/.generacion.XXXXXXXX")"
trap 'rm -f -- "$tmp_dir/localhost.crt" "$tmp_dir/localhost.key"; rmdir -- "$tmp_dir"' EXIT

openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 365 \
    -config /dev/null -subj '/CN=localhost' \
    -addext 'subjectAltName=DNS:localhost' \
    -addext 'basicConstraints=critical,CA:FALSE' \
    -addext 'keyUsage=critical,digitalSignature,keyEncipherment' \
    -addext 'extendedKeyUsage=serverAuth' \
    -out "$tmp_dir/localhost.crt" -keyout "$tmp_dir/localhost.key"

chmod 0600 "$tmp_dir/localhost.key"
chmod 0644 "$tmp_dir/localhost.crt"
ln -- "$tmp_dir/localhost.key" "$tmp_dir/localhost.crt" "$cert_dir/"
printf 'Certificado público generado: %s\n' "$cert"
