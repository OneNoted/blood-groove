#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

constant() { printf '\nconst %s: str = r###"%s\n"###\n' "$1" "$(cat "$2")"; }

mkdir -p build
blood build mixer --target wasm32-unknown-unknown --emit cdylib -o build/mixer.wasm
{
    echo "namespace groove"
    for page in study editor review rehearsal; do
        name=$(echo "$page" | tr '[:lower:]' '[:upper:]')
        constant "${name}_HTML" "studio/$page.html"
        constant "${name}_CSS" "studio/$page.css"
        constant "${name}_JS" "studio/$page.js"
    done
    constant TRIM_HTML studio/trim.html
    constant TIMELINE_JS studio/timeline.js
    printf '\nconst MIXER_WASM: str = "%s"\n' "$(base64 -w 0 < build/mixer.wasm)"
} > build/assets.blood
mv build/assets.blood cli/assets.blood
