#!/bin/sh
# CI: every 2-4 min installs our npm packages from the registry and publishes a new build-tools version
R=http://code.acme.test/pkg/acme/npm-local/npm/
mkdir -p /w && cd /w
printf "@acme:registry=%s\n//code.acme.test/pkg/acme/npm-local/npm/:_authToken=%s\n" "$R" "$CI_TOKEN" > /root/.npmrc
log() { echo "$(date -u +%FT%TZ) $*" >> /out/ci.log; }
i=0
while true; do
  sleep $((120 + $(od -An -N1 -tu1 /dev/urandom) % 120))
  i=$((i+1))
  rm -rf /w/app && mkdir -p /w/app && cd /w/app && echo '{"name":"app","version":"1.0.0"}' > package.json
  if npm install --no-audit --no-fund @acme/ui-kit@^2 @acme/build-tools >/tmp/o 2>&1; then log "install ok ui-kit=$(node -p "require('@acme/ui-kit/package.json').version") build-tools=$(node -p "require('@acme/build-tools/package.json').version")"; else log "install FAIL $(tail -c 300 /tmp/o | tr '\n' ' ')"; fi
  mkdir -p /w/bt && cd /w/bt
  v="1.$(date -u +%s).0"
  printf '{"name":"@acme/build-tools","version":"%s","main":"index.js"}' "$v" > package.json && echo "module.exports='$v'" > index.js
  if npm publish --registry "$R" >/tmp/p 2>&1; then log "publish ok build-tools@$v"; else log "publish FAIL build-tools@$v $(tail -c 300 /tmp/p | tr '\n' ' ')"; fi
done
