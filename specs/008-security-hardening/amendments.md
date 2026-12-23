# Amendments: Security hardening

Small changes to [spec 008](./spec.md), each agreed with the owner before it was built.

## A1 · A run only publishes what its own gate checked (2026-12-23)

| | |
|---|---|
| **Request** | Code review (owner, 23 Dec: "review the code on the website so i havn't done any stupid things"), finding 7 |
| **Class** | Small change: it closes a hole in the existing gate; no new mechanism |
| **Status** | Approved by the owner 23 Dec (08:55). Building |

**The problem.** The gate and the tests run first. If the run then saves new CISA data, it does `git pull --rebase`, which also brings in anything pushed since the run started. Those commits are published without having passed the gate or the tests, and the `deployed` tag moves past them, so the next run doesn't check them either. Reproduced in a throwaway repo with a publisher commit that changed code: the gate normally stops it; pushed mid-run, it went through.

**Decision**

- A run never pulls other commits in. The data steps (KEV, and Breach Wire in publish mode) commit and push **without** `git pull --rebase`.
- If the push is refused because `main` has moved, the run undoes its own data commit and publishes the commit it checked, with the data that commit had. The newer push has its own run waiting, which passes the gate and fetches the data again.
- As a second lock, before packaging: the commit being published must be the checked commit plus only this run's own data commits. Anything else stops the deploy.

**Trade-off**: in that rare case new CISA entries go live one run later, normally a few minutes.

**Acceptance check**: a test in a throwaway repo pushes a bad publisher commit mid-run: it isn't published, the `deployed` tag doesn't pass it, and the next gate stops it. With nothing pushed meanwhile, new CISA data is committed and published as today.

**Verified**: (after building)
