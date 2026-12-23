"""Every relative link in the docs points at something that exists (housekeeping H10)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\(([^)#\s]+)")


class DocLinks(unittest.TestCase):
    def test_no_broken_relative_links(self):
        docs = [ROOT / "README.md", ROOT / "SECURITY.md", *sorted((ROOT / "specs").rglob("*.md"))]
        broken = [f"{doc.relative_to(ROOT)} → {target}" for doc in docs for target in LINK.findall(doc.read_text("utf-8"))
                  if not re.match(r"[a-z]+:", target) and not (doc.parent / target).exists()]
        self.assertEqual(broken, [])


if __name__ == "__main__":
    unittest.main()
