"""
Shared pytest fixtures for Gitty Up tests.
"""

import subprocess
import tempfile
from pathlib import Path
from typing import Callable

import pytest


@pytest.fixture
def temp_dir() -> Path:
    """Provide a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def create_git_repo() -> Callable[[Path, str], Path]:
    """
    Factory fixture for creating git repositories.

    Returns a function that creates a git repo at the specified location.
    """

    def _create(base_path: Path, name: str) -> Path:
        """Create a git repository with initial commit."""
        repo_path = base_path / name
        repo_path.mkdir(parents=True, exist_ok=True)

        # Initialize git repo
        subprocess.run(
            ["git", "init"],
            cwd=repo_path,
            check=True,
            capture_output=True,
        )

        # Configure git
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=repo_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "Test User"],
            cwd=repo_path,
            check=True,
            capture_output=True,
        )

        # Create initial commit
        readme_path = repo_path / "README.md"
        readme_path.write_text(f"# {name}\n\nTest repository.\n")
        subprocess.run(
            ["git", "add", "."],
            cwd=repo_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "commit", "-m", "Initial commit"],
            cwd=repo_path,
            check=True,
            capture_output=True,
        )

        return repo_path

    return _create

