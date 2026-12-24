#!/bin/sh
set -eu
cd "$(dirname "$0")"

constant() { printf '\nconst %s: str = r###"%s\n"###\n' "$1" "$(cat "$2")"; }

echo "namespace groove"
for page in study editor review rehearsal; do
    name=$(echo "$page" | tr '[:lower:]' '[:upper:]')
    constant "${name}_HTML" "$page.html"
    constant "${name}_CSS" "$page.css"
    constant "${name}_JS" "$page.js"
done
constant TRIM_HTML trim.html
constant TIMELINE_JS timeline.js
printf '\nconst MIXER_WASM: str = "%s"\n' "$(base64 -w 0 < "$1")"
