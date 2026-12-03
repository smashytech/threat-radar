# Amendments: My stack (spec 004)

## A1 · VMware Tanzu is VMware (2026-12-03)

- **Request:** "under stax, vmware tanzu should be in the vmware section" (16:32).
- **Cause:** CISA's catalog files three Spring flaws under the vendor "VMware Tanzu" and the other VMware flaws under "VMware"; the site groups vendors by CISA's name exactly.
- **Decision** (owner: "Ok" to the recommended "everywhere", 16:35):
  - One rule, applied where the catalog is saved (`scripts/fetch_kev.py`): vendor "VMware Tanzu" becomes "VMware", and its products get "Tanzu " in front ("Spring Cloud" → "Tanzu Spring Cloud"), so the origin stays visible. Every page, feed, alert and check reads the merged catalog. The rule is a short list (`VENDOR_MERGE`) so another split vendor can be added in one line.
  - Saved stacks and shared stack links that ticked "VMware Tanzu" are moved to VMware when read (`cleanVendors`): named products get the same "Tanzu " prefix; "all Tanzu products" becomes the three Tanzu products by name (so it doesn't widen to all of VMware); a stack that already has "VMware, all products" keeps it.
  - CISA's own catalog link (CVE lookup) still opens CISA's original entry.
- **Check:** the Exploited vendor filter and My stack show one VMware (29 entries today) and no "VMware Tanzu"; a stored stack with "VMware Tanzu" ticked matches the Tanzu Spring flaws after the change.
- **Verified 2026-12-03:** tests in `scripts/test_fetch_kev.py` (Tanzu → VMware with the prefix, no double prefix, other vendors untouched) and `tests/stack.test.mjs` (named products, "all Tanzu" → the three products, "all of VMware" kept). Browser, with the catalog run through the new fetcher: the Exploited vendor filter lists VMware and no "VMware Tanzu"; the CVE lookup for CVE-2022-22963 says VMware · Tanzu Spring…; a stored stack with "VMware Tanzu" ticked reads "VMware (3 products) · 3 entries" and still matches the Tanzu flaw; no page errors. The live `kev.json` is rewritten by the deploy workflow's own fetch (the `data:` lane), not by hand.
