# codebox notes

Harness Open Source 3.3.0, one container `harness`, data in ./data/harness (SQLite database.sqlite, git repos, registry files).
Web, API, git over HTTP, registries: http://code.acme.test (edge, port 8080 on this host). Git over SSH: code.acme.test port 3022 (edge passes it to harness).
Admin: admin / Admin-acme-2026 (from the compose environment).

## People
| login | name | password | notes |
|---|---|---|---|
| alice | Alice Wong | Alice-acme-2026 | site admin, owner of all spaces |
| bob | Bob Lee | Bob-acme-2026 | developer, PAT "laptop" (used by devs) |
| carol | Carol Diaz | Carol-acme-2026 | developer, PAT "laptop" |
| Dan.Ruiz | Dan Ruiz | Dan-acme-2026 | partner, PAT "Partner-Sync" |
| erin | Erin Ng | Erin-acme-2026 | developer, PAT "laptop", SSH key "laptop" (devs pushes as erin over SSH) |
| ci-bot | CI bot | CiBot-acme-2026 | build bot, PATs "CI-Publish" (used by ci, ci-py) and "release-2025" |

## Spaces and repos
- acme: package registries pypi-local (Python), npm-local (npm), files (generic)
- platform: payments-api, ledger, infra
- web: storefront, Docs-Site
- Partner-Portal: portal

payments-api, ledger and storefront have the branch rule protect-main. Repos have pull requests with comments and reviews, labels, tags, and the webhook chat-bot to http://hooks/chat.

## Always running
- devs: bob pushes a branch to payments-api or storefront every 1.5-3 min, opens a PR or comments; erin pushes over SSH. Log data/devs/devs.log
- ci: npm install @acme/ui-kit + @acme/build-tools, publishes a new @acme/build-tools. Log data/ci/ci.log
- ci-py: pip download of our Python packages. Log data/ci/ci-py.log
- hooks: logs every webhook delivery to data/hooks/hooks.jsonl
Their tokens are in tools/devs.env. Edge access log: data/edge-logs/access.log and ssh.log.
