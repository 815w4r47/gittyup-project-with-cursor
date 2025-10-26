"""
Repository data model for Gitty Up.

Represents a git repository with its metadata and status.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class Repository:
    """
    Represents a git repository.

    Attributes:
        path: Absolute path to the repository
        name: Repository name (directory name)
        is_dirty: True if there are uncommitted changes or untracked files
        current_branch: Name of the current branch
        remotes: List of remote names
        has_untracked: True if there are untracked files
        has_uncommitted: True if there are uncommitted changes
        last_commit_date: Date of the last commit (if available)
    """

    path: Path
    name: str
    is_dirty: bool = False
    current_branch: str = ""
    remotes: List[str] = None
    has_untracked: bool = False
    has_uncommitted: bool = False
    last_commit_date: Optional[datetime] = None

    def __post_init__(self) -> None:
        """Initialize mutable defaults."""
        if self.remotes is None:
            self.remotes = []

        # Ensure path is absolute
        if not self.path.is_absolute():
            self.path = self.path.resolve()

    def __str__(self) -> str:
        """String representation of the repository."""
        return f"{self.name} ({self.path})"

    def __repr__(self) -> str:
        """Detailed string representation."""
        return (
            f"Repository(name='{self.name}', path='{self.path}', "
            f"is_dirty={self.is_dirty}, branch='{self.current_branch}')"
        )

    @property
    def relative_path(self) -> Path:
        """
        Get the relative path from current working directory.

        Returns:
            Relative path if possible, otherwise absolute path
        """
        try:
            return self.path.relative_to(Path.cwd())
        except ValueError:
            return self.path

    @property
    def has_remotes(self) -> bool:
        """Check if repository has any remotes configured."""
        return len(self.remotes) > 0

    @property
    def status_summary(self) -> str:
        """
        Get a brief status summary.

        Returns:
            Human-readable status string
        """
        if not self.is_dirty:
            return "clean"

        parts = []
        if self.has_uncommitted:
            parts.append("uncommitted changes")
        if self.has_untracked:
            parts.append("untracked files")

        return ", ".join(parts)

