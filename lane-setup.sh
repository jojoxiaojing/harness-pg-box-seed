#!/bin/bash
# Run INSIDE the lane as the lane user, from the folder that holds harness-box-world-v2.tgz.
# Puts the box in ~/codebox, starts it, waits until the load (incl. erin's ssh push) runs.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
W="$here/harness-box-world-v2.tgz"
echo "441f17d75c9c290d3a909396bfffee89ec81a638b39f86547a213bc94f98eec3  $W" | sha256sum -c -
grep -q "code.acme.test" /etc/hosts || { echo "127.0.0.1 code.acme.test" | sudo -n tee -a /etc/hosts >/dev/null || { echo "NEED /etc/hosts entry: 127.0.0.1 code.acme.test"; exit 1; }; }
[ -d ~/codebox ] && { echo "~/codebox already exists, stop"; exit 1; }
tar xzf "$W" -C ~
cd ~/codebox
for i in 1 2 3 4 5; do docker compose pull -q && break; echo "pull retry $i"; sleep 65; done
docker pull -q mirror.gcr.io/library/postgres:16-alpine || true
L=$(wc -l < data/devs/devs.log)
docker compose up -d
# the tarball was unpacked as this user; harness runs as root and git refuses repos owned by someone else
docker compose exec -T harness chown -R 0:0 /data
for i in $(seq 60); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://code.acme.test:8080/api/v1/system/health)" = 200 ] && break; sleep 3; done
for i in $(seq 120); do tail -n +$((L+1)) data/devs/devs.log | grep -q ssh-push && break; sleep 3; done
tail -n +$((L+1)) data/devs/devs.log
docker compose ps --format '{{.Name}} {{.State}}'
echo LANE-BOX-READY
