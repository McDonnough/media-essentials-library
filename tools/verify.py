"""Run from the repository root with python -I tools/verify.py."""
import os
import sys
from pathlib import Path


def main():
    if not sys.flags.isolated:
        raise SystemExit("Run python -I tools/verify.py for isolated interpreter startup")
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path[:0] = [str(root), str(root / "src")]
    for name in list(os.environ):
        if name.startswith("PYTEST_"):
            del os.environ[name]
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    args = sys.argv[1:]
    for arg in args:
        if arg in {"--collect-only", "-q", "-v", "-x"}:
            continue
        path = arg.split("::", 1)[0].replace("\\", "/")
        if not (path == "tests" or path.startswith("tests/")) or ".." in path or ":" in path:
            raise SystemExit("Use tests/ paths, --collect-only, -q, -v or -x only")
        if not Path(path).resolve().is_relative_to(root / "tests"):
            raise SystemExit("Test path outside repository tests")

    from tools import isolation

    isolation.install()
    import pytest

    if not any(not arg.startswith("-") for arg in args):
        args.append("tests")
    result = pytest.main(["-c", "pyproject.toml", "-p", "no:cacheprovider", *args])
    if not result:
        isolation.check()
    return result


if __name__ == "__main__":
    sys.exit(main())
