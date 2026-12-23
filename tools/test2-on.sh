#!/bin/bash
# ifoxp.top/test2 -> the live Midgard world (container portal-live, which serves spikes/portal-live).
# Run once, and again after tools/deploy-test.sh (that one rebuilds the site's config from the old image).
# The site is not restarted: nginx only re-reads its config; if portal-live is down, only /test2 answers 502.
set -e
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
docker network connect ifoxp-site_site-net portal-live 2>/dev/null || true
docker cp -q ifoxp-site-app:/etc/nginx/conf.d/default.conf "$W/old.conf"; cp "$W/old.conf" "$W/default.conf"
grep -q 'location ^~ /test2/' "$W/default.conf" || python3 -I - "$W/default.conf" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read()
blk = '''    # The live 3D world in progress: its own container, shown by link, kept out of search.
    location = /test2 { return 302 /test2/; }
    location ^~ /test2/tools/ { return 404; }
    location ^~ /test2/ {
        resolver 127.0.0.11 valid=30s;
        set $world http://portal-live;
        rewrite ^/test2/$ /world.html break;
        rewrite ^/test2/(.*)$ /$1 break;
        proxy_pass $world;
        proxy_hide_header Cache-Control;
        gzip_proxied any;
        add_header X-Robots-Tag "noindex, nofollow";
        add_header Cache-Control "no-cache, must-revalidate";
        add_header X-Content-Type-Options "nosniff";
    }

'''
a = '    location = /robots.txt {'; assert s.count(a) == 1; open(p, 'w').write(s.replace(a, blk + a, 1))
PY
grep -q 'location ^~ /test2/geo/p/' "$W/default.conf" || python3 -I - "$W/default.conf" <<'PY'
import sys; p = sys.argv[1]; s = open(p).read()
kept = '''    # Packed files carry the mark of their contents in the name: kept for ever.
    location ^~ /test2/geo/p/ {
        resolver 127.0.0.11 valid=30s;
        set $world http://portal-live;
        rewrite ^/test2/(.*)$ /$1 break;
        proxy_pass $world;
        proxy_hide_header Cache-Control;
        add_header X-Robots-Tag "noindex, nofollow";
        add_header Cache-Control "public, max-age=31536000, immutable";
        add_header X-Content-Type-Options "nosniff";
    }
    location ^~ /test2/tex/p/ {
        resolver 127.0.0.11 valid=30s;
        set $world http://portal-live;
        rewrite ^/test2/(.*)$ /$1 break;
        proxy_pass $world;
        proxy_hide_header Cache-Control;
        add_header X-Robots-Tag "noindex, nofollow";
        add_header Cache-Control "public, max-age=31536000, immutable";
        add_header X-Content-Type-Options "nosniff";
    }

'''
a = '    location ^~ /test2/ {'; assert s.count(a) == 1; open(p, 'w').write(s.replace(a, kept + a, 1))
PY
docker cp -q "$W/default.conf" ifoxp-site-app:/etc/nginx/conf.d/default.conf
docker exec ifoxp-site-app nginx -t || { docker cp -q "$W/old.conf" ifoxp-site-app:/etc/nginx/conf.d/default.conf; echo "config refused, old one put back"; exit 1; }
docker exec ifoxp-site-app nginx -s reload
# the same config in the image, so that it outlives a new container
printf 'FROM ifoxp-site:latest\nCOPY default.conf /etc/nginx/conf.d/default.conf\n' > "$W/Dockerfile"; rm "$W/old.conf"; docker build -q -t ifoxp-site:latest "$W"
