"""The roadmap work packages (SPEC.md §17): format, index and the table /lanjut-paket shows."""

import contextlib
import io
import os
import re
import unittest

from tools import packages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def spec_ids() -> set[str]:
    """The packages listed in SPEC.md §17 (its table rows start with the package ID)."""
    with open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8") as handle:
        return set(re.findall(r"^\| (PK-[VX]\d\d) \|", handle.read(), re.M))


SPEC_IDS = spec_ids()


class Packages(unittest.TestCase):
    def setUp(self):
        self.packages = packages.load()

    def test_every_package_of_the_spec_exists(self):
        self.assertGreaterEqual(len(SPEC_IDS), 12)
        self.assertEqual({p["id"] for p in self.packages}, SPEC_IDS)

    def test_format(self):
        self.assertEqual(packages.problems(self.packages), [])
        for package in self.packages:
            self.assertGreater(package["steps_total"], 0, package["id"])

    def test_dependencies(self):
        depends = {p["id"]: p["depends_on"] for p in self.packages}
        self.assertEqual(depends["PK-V06"], ["PK-X01"])
        # The fan curve packages from the PK-X03 decision (SPEC.md §16).
        self.assertEqual(depends["PK-X05"], ["PK-X04"])
        self.assertEqual(depends["PK-X06"], ["PK-X04"])
        self.assertEqual(depends["PK-X07"], ["PK-X04", "PK-X05"])
        for package_id in ("PK-X08", "PK-X09", "PK-X10", "PK-X11", "PK-X12"):
            self.assertEqual(depends[package_id], ["PK-X07"], package_id)
        self.assertEqual(sum(len(d) for d in depends.values()), 10)
        for package_id, needs in depends.items():  # every dependency is a package
            for other in needs:
                self.assertIn(other, depends, package_id)

    def test_problems_are_reported(self):
        broken = [dict(self.packages[0], size="XL", status="maybe", depends_on=["PK-Z99"], sections=["Scope"])]
        found = "\n".join(packages.problems(broken))
        for word in ("size", "status", "PK-Z99", "sections"):
            self.assertIn(word, found)

    def test_front_matter(self):
        data = packages.parse_front_matter("---\nid: PK-A\nsize: S # small\ndepends_on: [PK-B, PK-C]\n---\n# x\n")
        self.assertEqual(data, {"id": "PK-A", "size": "S", "depends_on": ["PK-B", "PK-C"]})
        with self.assertRaises(ValueError):
            packages.parse_front_matter("# no front matter\n")

    def test_suggestion_prefers_small_ready_packages(self):
        rows = [
            {"id": "PK-B", "size": "M", "status": "todo", "depends_on": []},
            {"id": "PK-C", "size": "S", "status": "todo", "depends_on": ["PK-D"]},
            {"id": "PK-D", "size": "L", "status": "in-progress", "depends_on": []},
            {"id": "PK-E", "size": "S", "status": "done", "depends_on": []},
        ]
        self.assertEqual(packages.suggestion(rows)["id"], "PK-B")
        rows[2]["status"] = "done"
        self.assertEqual(packages.suggestion(rows)["id"], "PK-C")

    def test_table_lists_id_size_status_and_dependencies(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(packages.main([]), 0)
        text = out.getvalue()
        self.assertIn("ID", text.splitlines()[0])
        for header in ("Size", "Status", "Depends on"):
            self.assertIn(header, text.splitlines()[0])
        self.assertRegex(text, r"PK-V06 .* PK-X01")
        suggested = packages.suggestion(self.packages)
        if suggested is not None:  # follows the status in the package files
            self.assertIn(f"Suggested next: {suggested['id']}", text)


class Index(unittest.TestCase):
    def test_readme_lists_every_package_without_status(self):
        with open(os.path.join(ROOT, "docs", "roadmap", "README.md"), encoding="utf-8") as handle:
            text = handle.read()
        for package_id in SPEC_IDS:
            self.assertIn(f"[{package_id}](packages/{package_id}.md)", text)
        header = next(line for line in text.splitlines() if line.startswith("| ID"))
        self.assertNotIn("Status", header)  # status lives only in the package files

    def test_index_matches_the_package_files(self):
        with open(os.path.join(ROOT, "docs", "roadmap", "README.md"), encoding="utf-8") as handle:
            rows = re.findall(r"^\| \[(PK-\w+)\]\([^)]*\) \| (.+?) \| (\w) \| (.+?) \|$", handle.read(), re.M)
        files = {p["id"]: p for p in packages.load()}
        for package_id, title, size, depends in rows:
            self.assertEqual(files[package_id]["title"], title)
            self.assertEqual(files[package_id]["size"], size)
            self.assertEqual(", ".join(files[package_id]["depends_on"]) or "—", depends)


if __name__ == "__main__":
    unittest.main()
