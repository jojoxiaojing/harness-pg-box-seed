#!/bin/sh
# builds a fresh box into $BOX and seeds it
set -e
BOX=${BOX:?}
KIT=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$BOX/data/harness" "$BOX/data/hooks" "$BOX/data/devs" "$BOX/data/ci" "$BOX/data/edge-logs"
cp -r "$KIT/compose.yml" "$KIT/edge" "$KIT/tools" "$BOX/"
: > "$BOX/tools/devs.env"
cd "$BOX"
docker compose up -d harness edge hooks
i=0; until [ "$(curl -s -o /dev/null -w '%{http_code}' http://code.acme.test:8080/api/v1/system/health)" = 200 ]; do i=$((i+1)); [ $i -gt 60 ] && exit 1; sleep 3; done
BOX="$BOX" python3 "$KIT/seed.py"
echo BOX-SEEDED
