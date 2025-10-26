"""
Helper utility functions for Gitty Up.

General-purpose utilities used across the application.
"""

import time
from pathlib import Path
from typing import Optional


def is_git_repository(path: Path) -> bool:
    """
    Check if a directory is a git repository.

    Args:
        path: Path to check

    Returns:
        True if path contains a .git directory, False otherwise
    """
    if not path.is_dir():
        return False

    git_dir = path / ".git"
    return git_dir.exists() and git_dir.is_dir()


def format_duration(seconds: float) -> str:
    """
    Format a duration in seconds to a human-readable string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted string (e.g., "1.23s", "45.6s", "2m 15s")
    """
    if seconds < 60:
        return f"{seconds:.2f}s"

    minutes = int(seconds // 60)
    remaining_seconds = seconds % 60

    if minutes < 60:
        return f"{minutes}m {remaining_seconds:.0f}s"

    hours = int(minutes // 60)
    remaining_minutes = minutes % 60
    return f"{hours}h {remaining_minutes}m"


def get_repository_name(path: Path) -> str:
    """
    Get the repository name from its path.

    Args:
        path: Path to the repository

    Returns:
        Repository name (directory name)
    """
    return path.name


def is_hidden_directory(path: Path) -> bool:
    """
    Check if a directory is hidden (starts with a dot).

    Args:
        path: Path to check

    Returns:
        True if directory name starts with '.'
    """
    return path.name.startswith(".")


def should_skip_directory(path: Path, follow_symlinks: bool = False) -> tuple[bool, Optional[str]]:
    """
    Determine if a directory should be skipped during scanning.

    Args:
        path: Path to check
        follow_symlinks: Whether to follow symbolic links

    Returns:
        Tuple of (should_skip: bool, reason: Optional[str])
    """
    # Skip if it's a symlink and we're not following them
    if path.is_symlink() and not follow_symlinks:
        return True, "symlink"

    # Skip hidden directories (except .git which we want to find)
    if is_hidden_directory(path) and path.name != ".git":
        return True, "hidden"

    # Common directories to skip for performance
    skip_patterns = {
        "node_modules",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".tox",
        "build",
        "dist",
        ".egg-info",
        "target",  # Rust
        "vendor",  # Go, PHP
    }

    if path.name in skip_patterns:
        return True, f"common skip pattern ({path.name})"

    return False, None


class Timer:
    """Simple timer context manager for measuring execution time."""

    def __init__(self) -> None:
        """Initialize the timer."""
        self.start_time: float = 0.0
        self.end_time: float = 0.0
        self.elapsed: float = 0.0

    def __enter__(self) -> "Timer":
        """Start the timer."""
        self.start_time = time.time()
        return self

    def __exit__(self, *args: object) -> None:
        """Stop the timer and calculate elapsed time."""
        self.end_time = time.time()
        self.elapsed = self.end_time - self.start_time

    @property
    def elapsed_seconds(self) -> float:
        """Get elapsed time in seconds."""
        return self.elapsed

    @property
    def formatted(self) -> str:
        """Get formatted elapsed time."""
        return format_duration(self.elapsed)

