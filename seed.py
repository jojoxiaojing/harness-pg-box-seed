#!/usr/bin/env python3
"""Seeds the Harness Open Source 3.3.0 box (SQLite) with a team's worth of data.
Needs: edge reachable as http://code.acme.test:8080 from here, git, twine/build, docker (node image for npm publish)."""
import json, os, random, subprocess, sys, tempfile, time, urllib.parse, urllib.request, urllib.error

BOX = os.environ.get("BOX", "/var/tmp/hbox")
BASE = os.environ.get("EDGE", "http://code.acme.test:8080")
API = BASE + "/api/v1"
random.seed(1128)

USERS = [  # uid, name, email, password
    ("alice", "Alice Wong", "alice.wong@acme.test", "Alice-acme-2026"),
    ("bob", "Bob Lee", "bob.lee@acme.test", "Bob-acme-2026"),
    ("carol", "Carol Diaz", "carol.diaz@acme.test", "Carol-acme-2026"),
    ("Dan.Ruiz", "Dan Ruiz", "dan.ruiz@acme.test", "Dan-acme-2026"),
    ("erin", "Erin Ng", "erin.ng@acme.test", "Erin-acme-2026"),
    ("ci-bot", "CI bot", "ci-bot@acme.test", "CiBot-acme-2026"),
]
TOK = {}


def call(method, path, body=None, tok=None, raw=False, ok=(200, 201, 204)):
    tok = tok or TOK["admin"]
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
                return b if raw else (json.loads(b) if b.strip() else {})
        except urllib.error.HTTPError as e:
            msg = e.read()[:300]
            if e.code == 500 and attempt < 5:  # sqlite "database is locked" under load
                time.sleep(2 + attempt)
                continue
            raise SystemExit(f"{method} {path} -> {e.code} {msg}")


def login(uid, pw):
    req = urllib.request.Request(API + "/login", method="POST", data=json.dumps({"login_identifier": uid, "password": pw}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())["access_token"]


def pat(uid, pw, ident):
    s = login(uid, pw)
    return call("POST", "/user/tokens", {"identifier": ident}, tok=s)["access_token"]


def enc(ref):
    return urllib.parse.quote(ref, safe="")


def sh(*a, cwd=None, env=None):
    subprocess.run(a, cwd=cwd, check=True, env={**os.environ, **(env or {})}, stdout=subprocess.DEVNULL)


def git_repo(path, files, commits):
    w = tempfile.mkdtemp(prefix="seed-")
    sh("git", "init", "-q", "-b", "main", w)
    for k, v in files.items():
        os.makedirs(os.path.dirname(os.path.join(w, k)) or w, exist_ok=True)
        open(os.path.join(w, k), "w").write(v)
    sh("git", "add", "-A", cwd=w)
    sh("git", "-c", "user.email=alice.wong@acme.test", "-c", "user.name=Alice Wong", "commit", "-qm", "initial import", cwd=w)
    for i in range(commits):
        open(os.path.join(w, "CHANGES.md"), "a").write(f"- change {i}\n")
        sh("git", "add", "-A", cwd=w)
        who = random.choice(USERS[:5])
        sh("git", "-c", f"user.email={who[2]}", "-c", f"user.name={who[1]}", "commit", "-qm", f"{path.split('/')[-1]}: change {i}", cwd=w)
    url = BASE.replace("http://", f"http://admin:{TOK['admin_pat']}@") + f"/git/{path}.git"
    sh("git", "push", "-q", url, "main", cwd=w)
    return w, url


def branch_push(w, url, br, n, who):
    sh("git", "checkout", "-q", "-B", br, "main", cwd=w)
    for i in range(n):
        open(os.path.join(w, f"{br.replace('/', '_')}.txt"), "a").write(f"work {i}\n")
        sh("git", "add", "-A", cwd=w)
        sh("git", "-c", f"user.email={who[2]}", "-c", f"user.name={who[1]}", "commit", "-qm", f"{br}: step {i}", cwd=w)
    sh("git", "push", "-q", url, br, cwd=w)
    sh("git", "checkout", "-q", "main", cwd=w)


def main():
    TOK["admin"] = login("admin", "Admin-acme-2026")
    TOK["admin_pat"] = call("POST", "/user/tokens", {"identifier": "seed-admin"})["access_token"]
    ids = {}
    for uid, name, email, pw in USERS:
        u = call("POST", "/admin/users", {"uid": uid, "display_name": name, "email": email, "password": pw})
        ids[uid] = u["id"]
    call("PATCH", "/admin/users/alice/admin", {"admin": True})
    # spaces
    for sp in ("acme", "platform", "web", "Partner-Portal"):
        call("POST", "/spaces", {"identifier": sp, "is_public": False})
    for sp, uid, role in [("acme", "alice", "space_owner"), ("platform", "alice", "space_owner"), ("web", "alice", "space_owner"),
                          ("acme", "ci-bot", "contributor"), ("acme", "bob", "reader"), ("acme", "carol", "reader"), ("acme", "erin", "reader"),
                          ("platform", "ci-bot", "executor"), ("web", "ci-bot", "executor"),
                          ("platform", "bob", "contributor"), ("platform", "carol", "contributor"), ("web", "bob", "contributor"),
                          ("web", "erin", "contributor"), ("platform", "Dan.Ruiz", "reader"), ("Partner-Portal", "Dan.Ruiz", "contributor"),
                          ("Partner-Portal", "erin", "reader")]:
        call("POST", f"/spaces/{enc(sp)}/members", {"user_uid": uid, "role": role})
    # tokens for people and bots (bob/ci-bot used by the live load)
    TOK["bob"] = pat("bob", "Bob-acme-2026", "laptop")
    TOK["carol"] = pat("carol", "Carol-acme-2026", "laptop")
    TOK["erin"] = pat("erin", "Erin-acme-2026", "laptop")
    TOK["ci"] = pat("ci-bot", "CiBot-acme-2026", "CI-Publish")
    pat("ci-bot", "CiBot-acme-2026", "release-2025")
    TOK["dan"] = pat("Dan.Ruiz", "Dan-acme-2026", "Partner-Sync")
    open(f"{BOX}/tools/devs.env", "w").write(f"BOB_TOKEN={TOK['bob']}\nCI_TOKEN={TOK['ci']}\n")
    # ssh keys
    kd = tempfile.mkdtemp()
    for uid, pw in (("bob", "Bob-acme-2026"), ("erin", "Erin-acme-2026")):
        from cryptography.hazmat.primitives.asymmetric import ed25519
        from cryptography.hazmat.primitives import serialization as S
        k = ed25519.Ed25519PrivateKey.generate()
        open(f"{kd}/{uid}", "wb").write(k.private_bytes(S.Encoding.PEM, S.PrivateFormat.OpenSSH, S.NoEncryption()))
        open(f"{kd}/{uid}.pub", "wb").write(k.public_key().public_bytes(S.Encoding.OpenSSH, S.PublicFormat.OpenSSH) + f" {uid}@laptop\n".encode())
        os.makedirs(f"{BOX}/keys", exist_ok=True)
        sh("cp", f"{kd}/{uid}", f"{kd}/{uid}.pub", f"{BOX}/keys/")
        call("POST", "/user/keys", {"identifier": "laptop", "content": open(f"{kd}/{uid}.pub").read().strip(), "scheme": "ssh", "usage": "auth"},
             tok=login(uid, pw))
    # repos
    repos = {}
    for path, n in [("platform/payments-api", 40), ("platform/ledger", 25), ("platform/infra", 12),
                    ("web/storefront", 35), ("web/Docs-Site", 15), ("Partner-Portal/portal", 10)]:
        parent, ident = path.rsplit("/", 1)
        call("POST", "/repos", {"identifier": ident, "parent_ref": parent, "default_branch": "main", "is_public": False})
        repos[path] = git_repo(path, {"README.md": f"# {ident}\n", "src/main.txt": "hello\n"}, n)
    # labels
    call("POST", f"/spaces/{enc('platform')}/labels", {"key": "needs-review", "color": "orange", "type": "static"})
    call("POST", f"/repos/{enc('platform/payments-api')}/labels", {"key": "Risk", "color": "red", "type": "dynamic"})
    # protection: main needs a PR with 1 approval, no force push, no delete (payments-api, ledger, storefront)
    for path in ("platform/payments-api", "platform/ledger", "web/storefront"):
        call("POST", f"/repos/{enc(path)}/rules", {
            "identifier": "protect-main", "type": "branch", "state": "active", "pattern": {"default": True},
            "definition": {"bypass": {"user_ids": [ids["alice"]]},
                           "pullreq": {"approvals": {"require_minimum_count": 1, "require_no_change_request": True},
                                       "comments": {"require_resolve_all": True}, "merge": {"strategies_allowed": ["squash", "merge"]}},
                           "lifecycle": {"delete_forbidden": True, "update_force_forbidden": True, "update_forbidden": True}}})
    # tags
    for path in ("platform/payments-api", "web/storefront"):
        w, url = repos[path]
        for t in ("v1.0.0", "v1.1.0", "v2.0.0"):
            sh("git", "-c", "user.email=alice.wong@acme.test", "-c", "user.name=Alice Wong", "tag", "-a", t, "-m", t, cwd=w)
        sh("git", "push", "-q", url, "--tags", cwd=w)
    # webhooks (secrets are encrypted with GITNESS_ENCRYPTER_SECRET)
    for path, trig in (("platform/payments-api", ["pullreq_created", "pullreq_merged", "pullreq_comment_created", "branch_updated"]),
                       ("web/storefront", ["pullreq_created", "pullreq_merged", "branch_updated", "tag_created"])):
        call("POST", f"/repos/{enc(path)}/webhooks", {"identifier": "chat-bot", "url": "http://hooks/chat", "enabled": True,
                                                       "insecure": True, "secret": "hook-secret-71c3", "triggers": trig})
    # pull requests with reviews, comments, merges
    people = {u[0]: u for u in USERS}
    for path in ("platform/payments-api", "platform/ledger", "web/storefront", "web/Docs-Site"):
        w, url = repos[path]
        ref = enc(path)
        for k in range(6):
            pool = ["bob", "erin"] if path.startswith("web/") else ["bob", "carol"]
            author = random.choice(pool)
            br = f"{author}/feature-{k}"
            branch_push(w, url, br, random.randint(1, 4), people[author])
            atok = TOK.get(author) or pat(author, people[author][3], f"seed-{k}")
            TOK.setdefault(author, atok)
            pr = call("POST", f"/repos/{ref}/pullreq", {"title": f"{author}: feature {k} for {path.split('/')[-1]}", "source_branch": br,
                                                        "target_branch": "main", "description": f"Implements feature {k}.\n\nNeeds review."}, tok=atok)
            num = pr["number"]
            reviewer = [x for x in pool if x != author][0]
            rtok = TOK[reviewer]
            c = call("POST", f"/repos/{ref}/pullreq/{num}/comments", {"text": f"Question about feature {k}: why this way?"}, tok=rtok)
            call("POST", f"/repos/{ref}/pullreq/{num}/comments", {"text": "Because the old way broke on retries.", "parent_id": c["id"]}, tok=atok)
            if k % 3 != 2:
                call("PUT", f"/repos/{ref}/pullreq/{num}/comments/{c['id']}/status", {"status": "resolved"}, tok=atok)
                sha = call("GET", f"/repos/{ref}/pullreq/{num}", tok=atok)["source_sha"]
                call("POST", f"/repos/{ref}/pullreq/{num}/reviews", {"commit_sha": sha, "decision": "approved"}, tok=rtok)
                if k % 3 == 0:
                    call("POST", f"/repos/{ref}/pullreq/{num}/merge", {"method": "squash", "source_sha": sha, "delete_source_branch": k == 0}, tok=atok)
            elif k == 5:
                call("POST", f"/repos/{ref}/pullreq/{num}/state", {"state": "closed"}, tok=atok)
    # registries: python + npm, space level
    for ident, ptype in (("pypi-local", "PYTHON"), ("npm-local", "NPM"), ("files", "GENERIC")):
        call("POST", "/registry?space_ref=acme", {"identifier": ident, "packageType": ptype, "parentRef": "acme", "config": {"type": "VIRTUAL"}})
    py_packages()
    npm_packages()
    print("SEED-DONE", json.dumps({k: (v if k in ("bob", "ci") else "...") for k, v in TOK.items()})[:200])


def py_packages():
    d = tempfile.mkdtemp(prefix="py-")
    for name, versions in (("Acme_Utils", ["1.0.0", "1.2.0", "1.3.0rc1", "1.3.0"]), ("acme-cli", ["0.9.0", "1.0.0"]),
                           ("acme.ledger-client", ["0.4.0", "0.4.1"])):
        for v in versions:
            p = f"{d}/{name}-{v}"
            os.makedirs(f"{p}/src/{name.lower().replace('-', '_').replace('.', '_')}", exist_ok=True)
            open(f"{p}/src/{name.lower().replace('-', '_').replace('.', '_')}/__init__.py", "w").write(f"__version__ = '{v}'\n")
            open(f"{p}/pyproject.toml", "w").write(f'[build-system]\nrequires=["setuptools>=61"]\nbuild-backend="setuptools.build_meta"\n[project]\nname="{name}"\nversion="{v}"\nrequires-python=">=3.9"\n')
            sh(os.environ.get("BUILD_PY", sys.executable), "-m", "build", "-q", "--no-isolation", p)
            for f in sorted(os.listdir(f"{p}/dist")):
                r = subprocess.run([os.environ.get("BUILD_PY", sys.executable), "-m", "twine", "upload", "--disable-progress-bar", "--repository-url",
                                    f"{BASE}/pkg/acme/pypi-local/python/", "-u", "ci-bot", "-p", TOK["ci"], f"{p}/dist/{f}"], capture_output=True, text=True)
                print("upload", f, r.returncode, (r.stdout + r.stderr)[-200:].replace("\n", " ") if r.returncode else "")

def npm_packages():
    d = tempfile.mkdtemp(prefix="npm-")
    script = ["set -e", f"printf '@acme:registry=http://code.acme.test/pkg/acme/npm-local/npm/\\n//code.acme.test/pkg/acme/npm-local/npm/:_authToken={TOK['ci']}\\n' > /root/.npmrc"]
    for name, versions in (("@acme/ui-kit", ["1.0.0", "2.0.0", "2.1.0", "2.2.0-beta.1"]), ("@acme/build-tools", ["1.0.0"])):
        for v in versions:
            safe = name.replace("@", "").replace("/", "_") + "_" + v
            os.makedirs(f"{d}/{safe}")
            open(f"{d}/{safe}/package.json", "w").write(json.dumps({"name": name, "version": v, "main": "index.js"}))
            open(f"{d}/{safe}/index.js", "w").write(f"module.exports = '{v}';\n")
            tag = " --tag beta" if "beta" in v else ""
            script.append(f"cd /p/{safe} && npm publish --registry http://code.acme.test/pkg/acme/npm-local/npm/{tag}")
    script.append("npm dist-tag add @acme/ui-kit@2.1.0 stable --registry http://code.acme.test/pkg/acme/npm-local/npm/ || true")
    subprocess.run(["docker", "run", "--rm", "--network", "codebox_box", "-v", f"{d}:/p", "mirror.gcr.io/library/node:22-alpine", "sh", "-c", "\n".join(script)], check=True)


if __name__ == "__main__":
    main()
