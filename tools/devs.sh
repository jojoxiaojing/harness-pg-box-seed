#!/bin/bash
# stands in for our developers: every 1.5-3 min a push, sometimes a new PR or a comment
set -u
B=http://code.acme.test/api/v1
G="http://bob:${BOB_TOKEN}@code.acme.test/git"
git config --global user.email bob@acme.test; git config --global user.name "Bob Lee"
mkdir -p /work /root/.ssh; cd /work
install -m 600 /keys/erin /root/.ssh/erin
# erin works over ssh; accept-new = trust on first use, refuse a changed host key
export GIT_SSH_COMMAND="ssh -i /root/.ssh/erin -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/root/.ssh/known_hosts -p 3022"
S="ssh://git@code.acme.test:3022"
erin_push() {
  d=/work/erin-storefront
  [ -d $d ] || git clone -q "$S/web/storefront.git" $d 2>/tmp/serr || { log "ssh-clone-fail web/storefront $(tr '\n' ' ' </tmp/serr)"; return; }
  cd $d
  git fetch -q origin 2>/tmp/serr && git checkout -q -B erin/docs-$n origin/main || { log "ssh-fetch-fail web/storefront $(tr '\n' ' ' </tmp/serr)"; cd /work; return; }
  echo "docs $n $(date -u +%FT%TZ)" >> DOCS.md && git add -A && git -c user.email=erin.ng@acme.test -c user.name="Erin Ng" commit -qm "docs $n"
  if git push -q origin erin/docs-$n 2>/tmp/serr; then log "ssh-push web/storefront erin/docs-$n $(git rev-parse HEAD)"; else log "ssh-push-fail web/storefront erin/docs-$n $(tr '\n' ' ' </tmp/serr)"; fi
  cd /work
}
# start numbering from the clock so a restarted container never reuses a branch name
n=$(( $(date +%s) / 10 ))
first=1
log() { echo "$(date -u +%FT%TZ) $*" >> /out/devs.log; }
while true; do
  if [ $first = 1 ]; then sleep 20; first=0; else sleep $((90 + RANDOM % 90)); fi
  n=$((n+1))
  r=$([ $((n % 2)) = 0 ] && echo platform/payments-api || echo web/storefront)
  d=/work/$(basename $r)
  [ -d $d ] || git clone -q "$G/$r.git" $d || { log "clone-fail $r"; continue; }
  cd $d
  br="bob/change-$n"
  git fetch -q origin && git checkout -q -B $br origin/main || { log "fetch-fail $r"; cd /work; continue; }
  echo "change $n $(date -u +%FT%TZ)" >> CHANGES.md && git add -A && git commit -qm "change $n"
  if git push -q origin $br 2>/tmp/err; then sha=$(git rev-parse HEAD); log "push $r $br $sha"; else log "push-fail $r $br $(tr '\n' ' ' </tmp/err)"; cd /work; continue; fi
  ref=$(echo $r | sed 's#/#%2F#g')
  if [ $((n % 3)) != 0 ]; then
    out=$(curl -s -m 30 -X POST "$B/repos/$ref/pullreq" -H "Authorization: Bearer $BOB_TOKEN" -H 'Content-Type: application/json' -d "{\"title\":\"Change $n\",\"source_branch\":\"$br\",\"target_branch\":\"main\",\"description\":\"automated change $n\"}")
    num=$(echo "$out" | sed -n 's/.*"number":\([0-9]*\).*/\1/p' | head -1)
    log "pr $r $br number=${num:-FAIL} $(echo "$out" | head -c 120)"
  else
    num=$(curl -s -m 30 "$B/repos/$ref/pullreq?state=open&limit=1" -H "Authorization: Bearer $BOB_TOKEN" | sed -n 's/.*"number":\([0-9]*\).*/\1/p' | head -1)
    if [ -n "$num" ]; then
      out=$(curl -s -m 30 -X POST "$B/repos/$ref/pullreq/$num/comments" -H "Authorization: Bearer $BOB_TOKEN" -H 'Content-Type: application/json' -d "{\"text\":\"looks fine, note $n\"}")
      cid=$(echo "$out" | sed -n 's/^{"id":\([0-9]*\).*/\1/p')
      log "comment $r pr=$num id=${cid:-FAIL}"
    fi
  fi
  cd /work
  erin_push
done
