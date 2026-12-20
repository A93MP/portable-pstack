"""Install a local skill copy and optionally opt a repository into pstack."""
import argparse
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "pstack/skills/pstack"


def install(root, opt_in):
    if not root.is_dir():
        raise ValueError("target must be an existing repository directory")
    target = root / ".agents/skills/pstack"
    instructions = root / "AGENTS.md"
    for path in (root / ".agents", target.parent, target):
        if path.is_symlink():
            raise ValueError(f"refusing to install through symlink {path}")
    if opt_in and (instructions.is_symlink() or
                   (instructions.exists() and not instructions.is_file())):
        raise ValueError("AGENTS.md must be a regular file")
    snippet = (HERE / "AGENTS.snippet.md").read_bytes()
    existing = instructions.read_bytes() if opt_in and instructions.exists() else b""
    if opt_in and b"## pstack workflow" in existing and snippet.strip() not in existing:
        raise ValueError("existing pstack policy differs, review AGENTS.snippet.md manually")
    if target.exists():
        def files(folder):
            return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts}
        if not target.is_dir() or files(target) != files(SOURCE):
            raise ValueError(f"existing {target} differs, review it before upgrading")
    else:
        shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("__pycache__"))
    if opt_in and snippet.strip() not in existing:
        with instructions.open("ab") as stream:
            if existing and not existing.endswith(b"\n"):
                stream.write(b"\n")
            stream.write(snippet)
    print(f"Skill available at {target}")
    if opt_in:
        print(f"Repository workflow enabled in {instructions}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("--opt-in", action="store_true", help="append the workflow to AGENTS.md")
    args = parser.parse_args()
    try:
        install(args.repository.resolve(), args.opt_in)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
