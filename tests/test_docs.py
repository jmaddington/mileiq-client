"""Tests for Task 12 deliverables: README and the month-export example.

These guard that the documented entry points actually exist and that the
example module is importable (so the docs don't drift from the public API).
"""

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_readme_exists_and_documents_public_api():
    readme = REPO_ROOT / "README.md"
    assert readme.is_file(), "README.md must exist"
    text = readme.read_text()
    # The README must reference the core public API symbols.
    for symbol in (
        "MileIQClient",
        "from_env",
        "iter_drives",
        "classify_drive",
        "DriveCategory",
    ):
        assert symbol in text, f"README should document {symbol}"


def test_export_month_example_is_importable():
    example = REPO_ROOT / "examples" / "export_month.py"
    assert example.is_file(), "examples/export_month.py must exist"
    spec = importlib.util.spec_from_file_location("export_month", example)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Importing must not perform any network/auth work — it only defines main().
    spec.loader.exec_module(module)
    assert callable(getattr(module, "main", None)), "example must expose a main() callable"
