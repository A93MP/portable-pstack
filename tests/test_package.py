from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "pstack/skills/pstack"


class PackageTests(unittest.TestCase):
    def test_links_and_anchors(self):
        for file in [ROOT / "README.md", *SKILL.rglob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", file.read_text()):
                path, _, anchor = link.partition("#")
                target = file.parent / path if path else file
                self.assertTrue(target.is_file(), (file, link))
                if anchor:
                    headings = re.findall(r"^#+ (.*)$", target.read_text(), re.M)
                    self.assertIn(anchor, [h.lower().replace(" ", "-") for h in headings])

    def test_routes(self):
        entry = (SKILL / "SKILL.md").read_text()
        routes = set(re.findall(r"\(playbooks/([\w-]+).md\)", entry))
        names = re.findall(r"^- \[([\w-]+)\]", (SKILL / "index.md").read_text(), re.M)
        self.assertEqual(routes, {p.stem for p in (SKILL / "playbooks").glob("*.md")})
        self.assertEqual(len(routes), 22)
        self.assertEqual(len(set(names)), 60)
        self.assertEqual(sum(name.startswith("principle-") for name in names), 24)
        source = ROOT.parent / "plugins-main/plugins-main/pstack/skills"
        if source.exists():
            self.assertEqual(set(names), {p.parent.name for p in source.glob("*/SKILL.md")})
            self.assertEqual(routes, {p.stem for p in (source / "poteto-mode/playbooks").glob("*.md")})
