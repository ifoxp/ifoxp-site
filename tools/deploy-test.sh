#!/bin/bash
# Puts the test build on ifoxp.top/test (the owner, 2026-12-02): the live site's image as it is, plus
#   /test/film/    - spikes/film (the Midgard film page)
#   /test/portal/  - spikes/portal: c/ (the projects page in progress, without its review shots), data/, media/
# with noindex, no long cache. The live pages are untouched; the previous image is kept as ifoxp-site:prev.
#   tools/deploy-test.sh            (from the repo folder; ~1 min, the site restarts for a few seconds)
#   FILM_ONLY=1 tools/deploy-test.sh  (the film page only; /test/portal stays as it is live)
set -e
cd "$(dirname "$0")/.."
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/test/portal"
rsync -a --exclude '*.md' spikes/film/ "$W/test/film/"
if [ -n "$FILM_ONLY" ]; then                                            # FILM_ONLY=1: the projects page as it is live now (its
  C=$(docker create ifoxp-site:latest); docker cp "$C:/usr/share/nginx/html/test/portal/." "$W/test/portal/"; docker rm "$C" > /dev/null   # session may be mid-work)
else
  rsync -a --exclude shots --exclude '*.md' spikes/portal/c/ "$W/test/portal/c/"
  rsync -a --exclude '*.md' spikes/portal/data spikes/portal/media "$W/test/portal/"
fi
printf '<!doctype html><meta http-equiv="refresh" content="0; url=film/"><meta name="robots" content="noindex">\n' > "$W/test/index.html"
docker run --rm --entrypoint cat ifoxp-site:prev /etc/nginx/conf.d/default.conf > "$W/default.conf" 2>/dev/null || docker run --rm --entrypoint cat ifoxp-site:latest /etc/nginx/conf.d/default.conf > "$W/default.conf"
grep -q 'location ^~ /test/' "$W/default.conf" || python3 - "$W/default.conf" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read()
blk = '''    # The new Midgard site in progress: shown by link, kept out of search, never cached long.
    location ^~ /test/ {
        add_header X-Robots-Tag "noindex, nofollow";
        add_header Cache-Control "no-cache, must-revalidate";
        add_header X-Content-Type-Options "nosniff";
        try_files $uri $uri/ =404;
    }

'''
a = '    location = /robots.txt {'; assert a in s; open(p, 'w').write(s.replace(a, blk + a, 1))
PY
docker image inspect ifoxp-site:prev > /dev/null 2>&1 || docker tag ifoxp-site:latest ifoxp-site:prev   # the live image before any test build
printf 'FROM ifoxp-site:prev\nCOPY default.conf /etc/nginx/conf.d/default.conf\nCOPY test /usr/share/nginx/html/test\n' > "$W/Dockerfile"
docker build -q -t ifoxp-site:latest "$W"
docker compose up -d --no-build app
sleep 6; docker exec ifoxp-site-app sh -c 'wget -qO- http://127.0.0.1:8080/test/film/ | head -c 120; echo; wget -qS --spider http://127.0.0.1:8080/ 2>&1 | head -1'
