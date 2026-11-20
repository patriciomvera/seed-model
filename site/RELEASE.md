# Hosting, identity and release gates

## Staging recommendation

- Use the loopback-only preview and the private draft PR for review. There is no hosted preview in scope.
- GitHub recorded a successful [Vercel check for the evidence base revision](https://github.com/patriciomvera/seed-world-model/commit/3e2887f3abbc1bb84e3b98f1903ae8b126e0acf3). The legacy `web/vercel.json` uses no build command, output directory `.`, clean URLs, and no trailing slash. The dashboard Root Directory, deployed address, deployment type and protection settings were not independently verified.
- Both repository-root and `web/` Vercel configs must exclude the dedicated `kai/seed-site-foundation` branch before its first push, using [Vercel's documented branch-level deployment guard](https://vercel.com/docs/project-configuration/git-configuration#gitdeploymentenabled). The branch-only guard does not disconnect the existing integration or change settings for other branches. Opening a PR as a draft alone does not prevent deployment.
- If a later hosted staging preview is authorized, use a separate static project with explicit [deployment protection](https://vercel.com/docs/deployment-protection), verify it while signed out, and keep production DNS untouched. A `noindex` tag and unlisted URL are not access control.

## Name and proposed address

Use **Seed Model | Artificial Organism Research** with author attribution and research descriptors. ByteDance uses [Seed Model Series](https://seed.bytedance.com/en/seed_model_portfolio); do not imply affiliation or rely on the name alone for discoverability. Retain the historical title **Seed World Model v0.1**.

Preferred first public address, if approved: an existing Simbionte path, e.g. `simbionte.org/research/seed-model` (no new registration; routing and hosting access remain to be verified). Consider a stand-alone domain only if a separate identity or hosting arrangement warrants it:

| Candidate | Standard one-year renewal, checked 2026-11-20 |
| --- | --- |
| `seedmodelresearch.org` | USD 11.84 ([Porkbun](https://porkbun.com/products/domains)) |
| `seedmodelresearch.com` | USD 11.81 ([Porkbun](https://porkbun.com/products/domains)) |
| `seedmodelresearch.cl` | CLP 9,990, VAT-exempt ([NIC Chile](https://nic.cl/dominios/tarifas.html)) |

This is published standard TLD pricing, not a quote or proof of availability. Names and premium/checkout terms are unverified; recheck the registry and registrar before a decision. No domain, DNS, credentials or billing changes are part of this work.

## Review readiness

- [x] Isolated static pages; replay and scientific artifacts unchanged.
- [x] Dated evidence matrix and explicit unresolved or failed gates.
- [x] All pinned GitHub evidence file paths verified against the review commit.
- [ ] Complete browser smoke check and review keyboard, desktop/mobile layout, replay interaction, and screenshots. The command is in the local README.
- [ ] Owner review of copy and evidence boundaries.

## Public launch (not approved)

- [ ] Get owner approval for the public artifact, audience, evidence links, canonical hostname and replay offering. Verify anonymous access to only the approved evidence; do not change private repo visibility as a shortcut.
- [ ] Approve domain and spend separately if needed. Select host, record current DNS and preserve mail/TXT records. Keep credentials and billing outside Git.
- [ ] Get authorized DNS and hosting changes. Use [provider DNS and HTTPS guidance](https://vercel.com/docs/domains/set-up-custom-domain), confirm certificate, redirects and canonical metadata, then confirm accessibility, link health and last-known-good rollback.
- [ ] Remove review-only indexing controls only for the approved public artifact. Keep history and document release and rollback owners.
