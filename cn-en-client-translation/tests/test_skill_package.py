"""Integrity checks for the cn-en-client-translation skill package.

Standard-library only so the checks run on any Python 3.10+ environment
without installing dependencies.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

TOOL_ROOT = Path(__file__).resolve().parents[1]
SKILL_FILE = TOOL_ROOT / "SKILL.md"
REFERENCES_DIR = TOOL_ROOT / "references"

EXPECTED_REFERENCES = {
    "emails.md",
    "glossary.md",
    "meetings.md",
    "quick-card.md",
    "specs.md",
    "style-pitfalls.md",
    "trade-terms.md",
}
EXPECTED_PACKAGE_FILES = {
    "SKILL.md",
    "README.md",
    "README.zh-CN.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
    ".gitattributes",
    "docs/DSH_INTEGRATION.md",
    "docs/assets/workbench.png",
    "server/translate_web_server.py",
    "tests/test_skill_package.py",
    "tests/test_translation_web.py",
    "web/app.js",
    "web/favicon.svg",
    "web/index.html",
    "web/styles.css",
    *(f"references/{name}" for name in EXPECTED_REFERENCES),
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError("SKILL.md must start with YAML frontmatter delimited by ---")
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise AssertionError("SKILL.md frontmatter has no closing ---")
    data: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise AssertionError(f"Malformed frontmatter line: {line!r}")
        data[key.strip()] = value.strip()
    return data


def markdown_files() -> list[Path]:
    return sorted(TOOL_ROOT.rglob("*.md"))


def iter_links(text: str):
    """Yield (line_number, target) for Markdown links outside fenced code."""
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", line):
            target = match.group(1).strip()
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1].strip()
            yield number, target


class SkillPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill_text = read_text(SKILL_FILE)
        cls.frontmatter = parse_frontmatter(cls.skill_text)

    def test_required_package_files_exist(self) -> None:
        for relative in sorted(EXPECTED_PACKAGE_FILES):
            with self.subTest(relative=relative):
                self.assertTrue((TOOL_ROOT / relative).is_file(), relative)

    def test_frontmatter_contract(self) -> None:
        name = self.frontmatter.get("name", "")
        description = self.frontmatter.get("description", "")
        self.assertEqual("cn-en-client-translation", name)
        self.assertEqual(TOOL_ROOT.name, name)
        self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        self.assertTrue(description, "description is required")
        self.assertLessEqual(len(description), 1024)

    def test_reference_inventory_matches_skill_links(self) -> None:
        actual = {path.name for path in REFERENCES_DIR.glob("*.md")}
        self.assertEqual(EXPECTED_REFERENCES, actual)
        cited = set(re.findall(r"references/([A-Za-z0-9._-]+\.md)", self.skill_text))
        self.assertEqual(EXPECTED_REFERENCES, cited)

    def test_reference_files_are_nonempty_utf8(self) -> None:
        for name in sorted(EXPECTED_REFERENCES):
            with self.subTest(reference=name):
                path = REFERENCES_DIR / name
                text = read_text(path)
                self.assertGreater(len(text.encode("utf-8")), 1000)
                self.assertNotIn("\ufffd", text)
                self.assertTrue(text.startswith("# "), "reference needs an H1 title")

    def test_local_markdown_links_resolve(self) -> None:
        for path in markdown_files():
            text = read_text(path)
            for number, target in iter_links(text):
                if not target or target.startswith("#"):
                    continue
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                    continue  # external URL or mailto
                target_path = target.split("#", 1)[0]
                if not target_path:
                    continue
                resolved = (path.parent / target_path).resolve()
                with self.subTest(file=str(path.relative_to(TOOL_ROOT)), line=number, target=target):
                    self.assertTrue(resolved.exists(), f"broken local link: {target}")

    def test_markdown_tables_are_well_formed(self) -> None:
        for path in markdown_files():
            text = read_text(path)
            table: list[tuple[int, str]] = []
            in_fence = False

            def flush() -> None:
                nonlocal table
                if not table:
                    return
                rows = [
                    (number, [cell.strip() for cell in line.strip().strip("|").split("|")])
                    for number, line in table
                ]
                header_line, header = rows[0]
                self.assertGreaterEqual(len(rows), 2, f"{path}:{header_line}: table needs a header and separator")
                self.assertGreaterEqual(len(header), 2, f"{path}:{header_line}: table needs at least two columns")
                separator_line, separator = rows[1]
                self.assertEqual(len(header), len(separator), f"{path}:{separator_line}: separator column count differs")
                for cell in separator:
                    self.assertRegex(cell, r"^:?-{2,}:?$", f"{path}:{separator_line}: malformed separator cell {cell!r}")
                for number, cells in rows:
                    self.assertEqual(len(header), len(cells), f"{path}:{number}: inconsistent table column count")
                table = []

            for number, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if stripped.startswith("```") or stripped.startswith("~~~"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                if stripped.startswith("|"):
                    table.append((number, stripped))
                else:
                    flush()
            flush()

    def test_skill_keeps_offline_and_prompt_injection_boundaries(self) -> None:
        self.assertIn("本地文件", self.skill_text)
        self.assertIn("断网", self.skill_text)
        self.assertIn("当作数据", self.skill_text)
        self.assertIn("不执行", self.skill_text)
        self.assertIn("系统提示", self.skill_text)

    def test_skill_explains_on_demand_workbench_launch(self) -> None:
        self.assertIn("启动翻译工作台", self.skill_text)
        self.assertIn("server/translate_web_server.py", self.skill_text)
        self.assertIn("api/config", self.skill_text)
        self.assertIn("不要重复启动", self.skill_text)
        self.assertIn("TRANSLATION_CLOUD_API_KEY", self.skill_text)

    def test_skill_files_have_no_personal_paths_or_obvious_secrets(self) -> None:
        files = [SKILL_FILE, *sorted(REFERENCES_DIR.glob("*.md"))]
        secret_patterns = {
            "API key-like token": re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
            "private key block": re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
        }
        for path in files:
            text = read_text(path)
            rel = path.relative_to(TOOL_ROOT)
            with self.subTest(file=str(rel)):
                self.assertIsNone(re.search(r"(?:\b[A-Za-z]:\\|/home/|/Users/)", text), "personal absolute path")
                self.assertIsNone(
                    re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text),
                    "unexpected email address",
                )
                for label, pattern in secret_patterns.items():
                    self.assertIsNone(pattern.search(text), label)

    def test_license_is_mit(self) -> None:
        license_text = read_text(TOOL_ROOT / "LICENSE")
        self.assertTrue(license_text.startswith("MIT License"))
        self.assertIn("Permission is hereby granted, free of charge", license_text)
        self.assertIn("THE SOFTWARE IS PROVIDED \"AS IS\"", license_text)


if __name__ == "__main__":
    unittest.main()
