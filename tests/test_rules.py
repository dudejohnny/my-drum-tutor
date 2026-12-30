import ast
import sys
import tokenize
from itertools import chain
from pathlib import Path

PACKAGE = "src"
ROOT = Path(__file__).parents[1]
SOURCE = ROOT / PACKAGE

CORE_FOLDERS = ["chart", "notation", "judging", "stats"]
CORE_FILES = [
    "outcome.py",
    "inputs/model.py",
    "inputs/mapping.py",
    "inputs/presets.py",
    "store/model.py",
    "audio/model.py",
    "audio/clock.py",
    "audio/schedule.py",
    "session/model.py",
    "session/plan.py",
    "session/practice.py",
]


def modules():
    return SOURCE.rglob("*.py")


def core_modules():
    folders = chain.from_iterable((SOURCE / name).rglob("*.py") for name in CORE_FOLDERS)
    files = (SOURCE / name for name in CORE_FILES)
    return chain(folders, (path for path in files if path.exists()))


def imported(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert not node.level, path
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


def is_core_import(name):
    top = name.split(".")[0]
    if top in sys.stdlib_module_names:
        return True
    if top != PACKAGE:
        return False
    parts = name.split(".")[1:]
    core_files = {name.removesuffix(".py").replace("/", ".") for name in CORE_FILES}
    return parts[0] in CORE_FOLDERS or any(
        ".".join(parts[:n]) in core_files for n in range(1, len(parts) + 1)
    )


def test_core_imports_only_the_standard_library_and_core():
    wrong = [
        (str(path.relative_to(SOURCE)), name)
        for path in core_modules()
        for name in imported(path)
        if not is_core_import(name)
        and not (path.parent.name == "chart" and name.split(".")[0] == "mido")
    ]
    assert wrong == []


def test_ui_reaches_no_shell():
    wrong = [
        (path.name, name)
        for path in (SOURCE / "ui").rglob("*.py")
        for name in imported(path)
        if name.split(".")[0] in {"sounddevice", "rtmidi2"}
        or (
            name.startswith(f"{PACKAGE}.store")
            and not name.startswith(f"{PACKAGE}.store.model")
        )
    ]
    assert wrong == []


def test_no_comments():
    found = []
    for path in chain(modules(), (ROOT / "tests").rglob("*.py")):
        with tokenize.open(path) as f:
            found += [
                (path.name, token.start[0])
                for token in tokenize.generate_tokens(f.readline)
                if token.type == tokenize.COMMENT
            ]
    assert found == []


def test_no_docstrings_or_annotations():
    documented = ast.FunctionDef, ast.ClassDef, ast.Module, ast.AsyncFunctionDef
    found = []
    for path in modules():
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, documented) and ast.get_docstring(node) is not None:
                found.append((path.name, "docstring"))
            if isinstance(node, ast.AnnAssign) or getattr(node, "annotation", None):
                found.append((path.name, "annotation", node.lineno))
    assert found == []


def test_no_function_returns_or_yields_a_tuple():
    found = [
        (str(path.relative_to(SOURCE)), node.lineno)
        for path in modules()
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Return | ast.Yield) and isinstance(node.value, ast.Tuple)
    ]
    assert found == []
