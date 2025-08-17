"""Utility functions for Procrastinope."""

from pathlib import Path


def get_root() -> Path:
    """Get the root directory of the Procrastinope project."""

    current = Path(__file__).resolve().parent

    def is_project_root(path: Path) -> bool:
        return (path / "pyproject.toml").exists()

    while current.parent != current and not is_project_root(current):
        current = current.parent

    if current.parent == current:
        raise ValueError("Couldn't find project root!")

    return current
