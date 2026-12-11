"""Smoke checks for the two skills and their shared demo."""

import re
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research_studio.shared.manifest import check_manifest


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.project = read_yaml(ROOT / "examples/demo/project.yaml")

    def test_skill_resources(self):
        for name in ("manuscript-studio", "figure-studio"):
            folder = ROOT / "skills" / name
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            header, body = text.split("---\n", 2)[1:]
            self.assertEqual(yaml.safe_load(header)["name"], name)
            ui = read_yaml(folder / "agents/openai.yaml")["interface"]
            self.assertIn("$" + name, ui["default_prompt"])
            for link in re.findall(r"\]\(([^)]+)\)", body):
                self.assertTrue((folder / link).is_file(), link)

    def test_profiles_are_distinct(self):
        folder = ROOT / "skills/figure-studio/assets/styles"
        profiles = {}
        for figure in self.project["figures"]:
            name = figure["profile"]
            profiles[name] = read_yaml(folder / (name + ".yaml"))
            self.assertEqual(profiles[name]["id"], name)
        self.assertTrue(profiles["exploration"]["export"]["tight"])
        self.assertFalse(profiles["nm-pub-v1"]["export"]["tight"])
        self.assertEqual(profiles["nm-pub-v1"]["page"]["width_mm"], 180)

    def test_valid_demo(self):
        self.assertEqual(check_manifest(self.project), (4, 3))

    def test_missing_panel(self):
        self.project["manuscript"]["callouts"][0]["panels"].append("z")
        with self.assertRaisesRegex(ValueError, "Introduction.*Fig1.*z"):
            check_manifest(self.project)

    def test_duplicate_panel(self):
        self.project["figures"][0]["panels"].append("a")
        with self.assertRaisesRegex(ValueError, "Duplicate panel"):
            check_manifest(self.project)

    def test_duplicate_figure(self):
        self.project["figures"].append(self.project["figures"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate figure"):
            check_manifest(self.project)

    def test_unknown_figure(self):
        self.project["manuscript"]["callouts"][0]["figure"] = "Fig9"
        with self.assertRaisesRegex(ValueError, "missing figure Fig9"):
            check_manifest(self.project)
