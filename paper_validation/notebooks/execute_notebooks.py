"""Execute all paper-validation notebooks from the repository root in place."""
from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent


def main() -> None:
    for path in sorted(HERE.glob("[0-9][0-9]_*.ipynb")):
        notebook = nbformat.read(path, 4)
        NotebookClient(notebook, timeout=600, kernel_name="python3").execute(cwd=str(REPO_ROOT))
        nbformat.write(notebook, path)
        print(f"Executed {path.name}")


if __name__ == "__main__":
    main()
