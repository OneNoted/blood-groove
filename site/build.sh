#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
home=https://onenoted.github.io/blood-groove
out=$PWD/build/site
work=$PWD/build/site-work
groove=$PWD/build/groove
examples=$PWD/examples

rm -rf "$out" "$work"
mkdir -p "$out/studio" "$out/practice" "$work"
cp site/*.js site/*.css site/*.svg site/*.png site/*.webp site/*.woff2 site/*.flac site/sitemap.xml build/viewer.wasm "$out/"

run() {
    printf '$ groove'
    for word in "$@"; do case $word in *' '*) printf ' "%s"' "$word" ;; *) printf ' %s' "$word" ;; esac; done
    echo
    "$groove" "$@"
}

(
    cd "$work"
    {
        run demo citrus.wav
        run encode citrus.wav citrus.flac --tag "TITLE=Citrus FM"
        run verify citrus.flac
        echo
        run loudness citrus.flac
        echo
        run study citrus.flac citrus.html --map mid
    } > session
    {
        run cut citrus.flac hook.flac 0:02 0:06
        run decode citrus.flac part.wav --range 0:02 0:06
        run compare part.wav hook.flac
    } > cut
    "$groove" duet "$examples/cairn.duet" -o cairn.wav --voice wire > duet
    "$groove" encode cairn.wav cairn.flac --tag TITLE=Cairn
    "$groove" editor citrus.flac studio.html --edit "$examples/turning.json"
    "$groove" study cairn.flac practice.html --score "$examples/cairn.duet" --map 1 --tune --columns 252
)
cp "$work/citrus.flac" "$work/cairn.flac" "$out/"

size=$(wc -c < build/viewer.wasm)
awk -v work="$work" -v kilobytes="$(((size + 500) / 1000))" '
    function paste(name,   line, gap) {
        gap = ""
        while ((getline line < (work "/" name)) > 0) {
            gsub(/&/, "\\&amp;", line)
            gsub(/</, "\\&lt;", line)
            if (line ~ /^\$ /) line = "<b>" line "</b>"
            printf "%s%s", gap, line
            gap = "\n"
        }
    }
    /@@(CUT|SESSION)@@/ {
        split($0, around, "@@")
        printf "%s", around[1]
        paste(tolower(around[2]))
        print around[3]
        next
    }
    { sub(/@@WASM@@/, kilobytes); print }
' site/index.html > "$out/index.html"

room() {
    awk -v home="$home" -v room="$1" -v title="$2" -v about="$3" '
        function meta(key, name, text) { print "<meta " key "=\"" name "\" content=\"" text "\">" }
        /^<title>/ && !placed {
            placed = 1
            print "<title>" title "</title>"
            meta("name", "description", about)
            print "<link rel=\"canonical\" href=\"" home "/" room "/\">"
            meta("name", "theme-color", "#101518")
            meta("property", "og:type", "website")
            meta("property", "og:site_name", "Groove")
            meta("property", "og:title", title)
            meta("property", "og:description", about)
            meta("property", "og:url", home "/" room "/")
            meta("property", "og:image", home "/card.png")
            meta("property", "og:image:width", "1200")
            meta("property", "og:image:height", "630")
            meta("property", "og:image:alt", "The spectrogram of a song in dark blue, plum, coral and yellow, under the words Look inside a FLAC file")
            meta("name", "twitter:card", "summary_large_image")
            print "<link rel=\"icon\" href=\"../icon.svg\" type=\"image/svg+xml\">"
            print "<link rel=\"apple-touch-icon\" href=\"../touch.png\">"
            print "<script type=\"application/ld+json\">{\"@context\":\"https://schema.org\",\"@type\":\"WebPage\",\"name\":\"" title "\",\"url\":\"" home "/" room "/\",\"about\":{\"@id\":\"" home "/#groove\"}}</script>"
            next
        }
        /^<div class="brand">/ && !marked {
            marked = 1
            sub(/<div class="brand">/, "<a class=\"brand\" href=\"../\" title=\"About Groove\" style=\"height:auto;padding:0;border:0;background:none;font-size:23px;font-weight:720\">")
            sub(/<\/div>/, "</a>")
        }
        { sub(/img-src data:/, "img-src data: \047self\047"); print }
    ' "$work/$1.html" > "$out/$1/index.html"
}

room studio "Montage studio: rearrange a song in your browser" \
    "Cut a song into clips, reverse them, crossfade them and hear the mix at once. Save the edit list, and the program renders the same samples as FLAC."
room practice "Practice page: hear which notes are out of tune" \
    "A plucked string line against its score: a spectrogram with the pitch drawn on top, and how many cents each of 25 notes is away from the guide."
chmod -R u=rwX,go=rX "$out"
