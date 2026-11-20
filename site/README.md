# Seed Model research site · local review

This is a static research site, separate from the historical **Seed World Model v0.1** instrument in `web/`. There is no build, JavaScript runtime, analytics, hosted experiment, or deployment step for the research pages.

From the repository root (Python 3.10+):

```sh
python3 site/preview.py
```

Open <http://127.0.0.1:8765/site/>. The server binds to loopback only. It serves `site/` and `web/` and maps the historical `/swm/public/` asset path to `web/public/` without editing the archived replay. Do not run `vercel`, change DNS, or publish this checkout.

## Review and screenshots

- Review the evidence and page map in [PROVENANCE.md](PROVENANCE.md).
- See [RELEASE.md](RELEASE.md) for staging, identity, and launch gates.
- With Playwright and Chromium available, leave the preview server running and run:

```sh
python3 site/check_preview.py --screenshots /tmp/seed-review
# With a system Chromium, pass --chromium /path/to/chromium.
```

The optional browser check exercises seven pages at widths 320, 390, 768, and 1440 CSS pixels, navigation, keyboard entry, and the replay's data and scrubber. It captures home and the EXP-006 model record on desktop/mobile, plus the evidence index on mobile. Review the images visually, especially narrow navigation and the EXP-006 status. This is a smoke test, not a WCAG audit.

Pinned GitHub evidence requires access to the private repository. Confirm public equivalents or approved exports before launch.
