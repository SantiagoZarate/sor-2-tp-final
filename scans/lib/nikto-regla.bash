# Conserva el motor nativo y limita el conjunto de pruebas a una regla literal.
preparar_nikto_regla() {
    local runtime=$1 nikto_dir=$2 out=$3 id=$4 uri=$5 file
    mkdir -- "$runtime/db" "$runtime/plugins"
    for file in db_404_strings db_headers_suggested db_outdated db_useragents db_variables; do
        ln -s -- "$nikto_dir/databases/$file" "$runtime/db/$file"
    done
    for file in LW2.pm nikto_core.plugin nikto_tests.plugin nikto_report_json.plugin; do
        ln -s -- "$nikto_dir/plugins/$file" "$runtime/plugins/$file"
    done

    capture "$out" regla awk -F, -v "id=\"$id\"" '$1 == id { print; filas++ } END { if (filas != 1) exit 1 }' \
        "$nikto_dir/databases/db_tests"
    grep -Fq ",\"$uri\",\"GET\"," "$out/regla.stdout.txt"
    cp -- "$out/regla.stdout.txt" "$runtime/db/db_tests"
    cat > "$runtime/nikto.conf" <<EOF
EXECDIR=$nikto_dir
PLUGINDIR=$runtime/plugins
DBDIR=$runtime/db
TEMPLATEDIR=$nikto_dir/templates
CHECKMETHODS=GET
@@DEFAULT=tests;report_json
EOF
    cp -- "$runtime/nikto.conf" "$out/nikto.conf.txt"
    capture "$out" nikto-version perl "$nikto_dir/nikto.pl" -config "$runtime/nikto.conf" -nocheck -Version
    capture "$out" insumos sha256sum "$nikto_dir/nikto.pl" "$nikto_dir/databases/db_tests" \
        "$runtime/db/"* "$runtime/plugins/"*
}

limpiar_nikto_regla() {
    local runtime=$1
    rm -f -- "$runtime"/db/* "$runtime"/plugins/* "$runtime/nikto.conf"
    rmdir -- "$runtime/db" "$runtime/plugins" "$runtime"
}
