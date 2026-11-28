# Harness Open Source 3.3.0 box (SQLite, one instance, live load)

Setup for a task on harness/harness @c7470a71a698fe91f07dc0a6630e594db3354ad3: a running Harness box on SQLite behind nginx, with users, spaces, repos, pull requests, branch rules, webhooks and Python/npm registries, plus containers that keep using it (git pushes over HTTP and SSH, PRs, comments, npm install/publish, pip downloads, webhook receiver).

- `harness-box-world-v2.tgz`: the seeded box (sha256 441f17d75c9c290d3a909396bfffee89ec81a638b39f86547a213bc94f98eec3). `lane-setup.sh` unpacks it to ~/codebox, starts it and waits until the load runs. Needs docker and `127.0.0.1 code.acme.test` in /etc/hosts.
- `build-box.sh` + `seed.py`: how the world was built from an empty Harness (BOX=/path sh build-box.sh). Needs python3, git, build/twine, docker.
- `compose.yml`, `edge/`, `tools/`: the box itself (tools/devs.env is filled by seed.py).
- `NOTES.md`: people, spaces, repos, registries.
