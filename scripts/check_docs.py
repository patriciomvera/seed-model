"""Validate tracked Markdown links locally, including paths in historical notes."""
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'\]\((?:<([^>\n]+)>|([^\s)]+))(?:\s+"[^"]*")?\)')


def check():
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "*.md"], cwd=ROOT
    ).decode("utf-8").strip("\0").split("\0")
    broken = []
    checked = 0
    for name in files:
        doc = ROOT / name
        for i, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
            for match in LINK.finditer(line):
                url = urlsplit(match[1] or match[2])
                if url.scheme or url.netloc or not url.path:
                    continue
                path = unquote(url.path)
                target = (ROOT / path[1:] if path.startswith("/") else doc.parent / path)
                checked += 1
                if not target.resolve().is_relative_to(ROOT) or not target.exists():
                    broken.append(f"{name}:{i}  {path}")
    if broken:
        raise SystemExit("Unresolved repository links\n" + "\n".join(broken))
    print(f"Verified {checked} relative paths in {len(files)} Markdown files.")


if __name__ == "__main__":
    check()
