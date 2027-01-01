"""Integrity checks for the Line Art Studio tool and its DSH skill package."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

TOOL_ROOT = Path(__file__).resolve().parents[1]
SKILL_FILE = TOOL_ROOT / "SKILL.md"
SKIP_DIRS = {".venv", "venv", "__pycache__", ".git", ".pytest_cache"}

EXPECTED_FILES = {
    "SKILL.md",
    "README.md",
    "README.zh-CN.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
    "requirements.txt",
    ".gitattributes",
    ".gitignore",
    "scripts/lineart_core.py",
    "scripts/lineart_cli.py",
    "server/lineart_web_server.py",
    "web/index.html",
    "web/styles.css",
    "web/app.js",
    "web/favicon.svg",
    "docs/DSH_INTEGRATION.md",
    "docs/assets/workbench.png",
    "tests/test_lineart_core.py",
    "tests/test_lineart_web.py",
    "tests/test_skill_package.py",
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError("SKILL.md must start with YAML frontmatter")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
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
    result = []
    for path in sorted(TOOL_ROOT.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.relative_to(TOOL_ROOT).parts):
            continue
        result.append(path)
    return result


def iter_links(text: str):
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", line):
            target = match.group(1).strip()
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1].strip()
            yield number, target


class LineArtPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill_text = read_text(SKILL_FILE)
        cls.frontmatter = parse_frontmatter(cls.skill_text)

    def test_required_files_exist(self) -> None:
        for relative in sorted(EXPECTED_FILES):
            with self.subTest(file=relative):
                self.assertTrue((TOOL_ROOT / relative).is_file(), relative)
        self.assertGreater((TOOL_ROOT / "docs/assets/workbench.png").stat().st_size, 10_000)

    def test_skill_frontmatter(self) -> None:
        self.assertEqual("lineart-studio", self.frontmatter.get("name"))
        description = self.frontmatter.get("description", "")
        self.assertTrue(description)
        self.assertLessEqual(len(description), 1024)
        self.assertIn("line art", description.lower())
        self.assertIn("PNG", description)
        self.assertIn("SVG", description)
        self.assertIn("ICO", description)

    def test_skill_documents_cli_and_workbench_launch(self) -> None:
        self.assertIn("启动线稿工作台", self.skill_text)
        self.assertIn("lineart_cli.py", self.skill_text)
        self.assertIn("api/config", self.skill_text)
        self.assertIn("8790", self.skill_text)
        self.assertIn("color_illustration", self.skill_text)
        self.assertIn("color_render", self.skill_text)
        self.assertIn("编号标注", self.skill_text)
        self.assertIn("/api/export", self.skill_text)
        self.assertIn("不要重复启动", self.skill_text)
        self.assertIn("lineartization", self.skill_text)

    def test_local_markdown_links_resolve(self) -> None:
        for path in markdown_files():
            for number, target in iter_links(read_text(path)):
                if not target or target.startswith("#"):
                    continue
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                    continue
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
                self.assertGreaterEqual(len(rows), 2, f"{path}:{header_line}: table needs header and separator")
                self.assertGreaterEqual(len(header), 2, f"{path}:{header_line}: table needs at least two columns")
                separator_line, separator = rows[1]
                self.assertEqual(len(header), len(separator), f"{path}:{separator_line}: separator column count differs")
                for cell in separator:
                    self.assertRegex(cell, r"^:?-{2,}:?$", f"{path}:{separator_line}: malformed separator")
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

    def test_tool_files_have_no_personal_absolute_paths(self) -> None:
        files = [
            SKILL_FILE,
            TOOL_ROOT / "README.md",
            TOOL_ROOT / "README.zh-CN.md",
            *sorted((TOOL_ROOT / "scripts").glob("*.py")),
            *sorted((TOOL_ROOT / "server").glob("*.py")),
            *sorted((TOOL_ROOT / "web").glob("*")),
        ]
        for path in files:
            if not path.is_file() or path.suffix.lower() == ".png":
                continue
            text = read_text(path)
            with self.subTest(file=str(path.relative_to(TOOL_ROOT))):
                self.assertIsNone(re.search(r"\b[A-Za-z]:\\Users\\", text), "personal absolute path")
                self.assertIsNone(re.search(r"sk-[A-Za-z0-9]{20,}", text), "API-key-like token")

    def test_logo_and_web_assets_have_no_remote_references(self) -> None:
        index = read_text(TOOL_ROOT / "web/index.html")
        self.assertNotIn("http://", index)
        self.assertNotIn("https://", index)
        self.assertNotIn("cdn", index.lower())
        self.assertIn('id="dropZone"', index)
        self.assertIn('id="downloadIco"', index)
        self.assertIn('id="annotationLayer"', index)
        self.assertIn('id="addAnnotationBtn"', index)


if __name__ == "__main__":
    unittest.main()
