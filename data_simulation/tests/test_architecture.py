"""AST-based Clean Architecture boundary, scope, and domain unit tests."""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest

from app.domain.taxonomy import CATEGORIES, infer_brand_id, pick_cohort_category, slugify_vietnamese

APP_DIR = Path(__file__).resolve().parent.parent / "app"


def _imported_modules(py_file: Path) -> set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
    return imports


def _layer_imports(layer_name: str) -> dict[str, set[str]]:
    return {
        f.name: _imported_modules(f)
        for f in sorted((APP_DIR / layer_name).glob("*.py"))
    }


@pytest.mark.unit
def test_domain_layer_has_no_outer_or_io_dependencies() -> None:
    forbidden = ("app.core", "app.application", "app.infrastructure", "app.presentation", "httpx")
    for fname, modules in _layer_imports("domain").items():
        violations = [m for m in modules if m.startswith(forbidden)]
        assert not violations, f"domain/{fname} imports forbidden modules: {violations}"


@pytest.mark.unit
def test_core_layer_only_depends_on_stdlib_and_domain() -> None:
    forbidden = ("app.application", "app.infrastructure", "app.presentation", "httpx")
    for fname, modules in _layer_imports("core").items():
        violations = [m for m in modules if m.startswith(forbidden)]
        assert not violations, f"core/{fname} imports forbidden modules: {violations}"


@pytest.mark.unit
def test_application_layer_does_not_depend_on_infrastructure_or_presentation() -> None:
    forbidden = ("app.infrastructure", "app.presentation", "httpx")
    for fname, modules in _layer_imports("application").items():
        violations = [m for m in modules if m.startswith(forbidden)]
        assert not violations, f"application/{fname} imports forbidden modules: {violations}"


@pytest.mark.unit
def test_presentation_layer_does_not_depend_on_infrastructure() -> None:
    forbidden = ("app.infrastructure", "httpx")
    for fname, modules in _layer_imports("presentation").items():
        violations = [m for m in modules if m.startswith(forbidden)]
        assert not violations, f"presentation/{fname} imports forbidden modules: {violations}"


@pytest.mark.unit
def test_no_admin_or_assistant_endpoints_in_app() -> None:
    for py_file in sorted(APP_DIR.rglob("*.py")):
        source = py_file.read_text(encoding="utf-8")
        assert "/admin/" not in source, f"Found forbidden /admin/ path in {py_file}"
        assert "/assistant" not in source, f"Found forbidden /assistant path in {py_file}"


@pytest.mark.unit
def test_all_source_files_stay_within_200_lines() -> None:
    for py_file in sorted(APP_DIR.rglob("*.py")):
        line_count = len(py_file.read_text(encoding="utf-8").splitlines())
        assert line_count <= 200, f"{py_file.relative_to(APP_DIR)} has {line_count} lines (> 200)"


@pytest.mark.unit
def test_domain_taxonomy_helpers() -> None:
    assert slugify_vietnamese("Điện Thoại Đẹp 100% — Chính Hãng!") == "dien-thoai-dep-100-chinh-hang"
    assert slugify_vietnamese("!!!") == "san-pham"
    assert infer_brand_id("Tai nghe Sony WH-1000XM5") == "00000003-0000-0000-0006-000000000003"
    assert infer_brand_id("Áo thun cotton basic") is None
    picked = pick_cohort_category(random.Random(1), 1)
    assert picked.num in CATEGORIES
