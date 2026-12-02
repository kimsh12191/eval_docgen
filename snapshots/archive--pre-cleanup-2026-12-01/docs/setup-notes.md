# Setup notes

## Connectivity check (2026-12-01)

| Hypothesis | Experiment | Result |
|---|---|---|
| Repo is readable | `git clone --depth 1` | OK (repo was empty) |
| Push works | push this commit to `test/connect-check` | see below |

Failure plan: if push is rejected, run `check_repo_access` to tell a GitHub App
install problem from a permission problem, then re-attach with push access.
