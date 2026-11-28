#!/bin/sh
# CI for the Python side: every 2-4 min downloads our internal packages the way the build does
log() { echo "$(date -u +%FT%TZ) $*" >> /out/ci-py.log; }
IDX="http://ci-bot:${CI_TOKEN}@code.acme.test/pkg/acme/pypi-local/python/simple"
while true; do
  sleep $((120 + $(od -An -N1 -tu1 /dev/urandom) % 120))
  rm -rf /tmp/dl && mkdir -p /tmp/dl
  for spec in "Acme-CLI>=1.0" "acme.ledger-client==0.4.1"; do
    if pip download -q --no-deps --trusted-host code.acme.test --index-url "$IDX" -d /tmp/dl "$spec" >/tmp/o 2>&1; then log "ok $spec $(ls /tmp/dl | tr '\n' ' ')"; else log "FAIL $spec $(tail -c 200 /tmp/o | tr '\n' ' ')"; fi
  done
  # the old build still pins the utils wheel by its file URL
  W="http://ci-bot:${CI_TOKEN}@code.acme.test/pkg/acme/pypi-local/python/files/Acme-Utils/1.3.0/acme_utils-1.3.0-py3-none-any.whl"
  if wget -qO /tmp/dl/u.whl "$W" 2>/tmp/o && [ -s /tmp/dl/u.whl ]; then log "ok Acme-Utils 1.3.0 $(sha256sum /tmp/dl/u.whl | cut -c1-16)"; else log "FAIL Acme-Utils 1.3.0 $(tail -c 200 /tmp/o | tr '\n' ' ')"; fi
done
