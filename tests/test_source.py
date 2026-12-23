import ast
import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "jarvis"


def test_python_has_no_comments_or_docstrings():
    for path in ROOT.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            assert token.type != tokenize.COMMENT, f"{path}:{token.start[0]}"
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                assert ast.get_docstring(node) is None, f"{path}:{getattr(node, 'name', 'module')}"


def strip_strings(source: str) -> str:
    return re.sub(r"`(?:\\.|[^`\\])*`|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'", '""', source)


def test_web_assets_have_no_comments():
    for path in (ROOT / "web").rglob("*"):
        if path.suffix in (".js", ".css"):
            code = strip_strings(path.read_text(encoding="utf-8"))
            assert "/*" not in code, path
            if path.suffix == ".js":
                assert not re.search(r"(^|[\s;{}(])//", code, re.M), path
        if path.suffix == ".html":
            assert "<!--" not in path.read_text(encoding="utf-8"), path
