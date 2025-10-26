"""
Result models for Gitty Up operations.

Contains models for operation results and summaries.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from gittyup.models.repository import Repository


@dataclass
class ScanResult:
    """
    Result of a directory scan operation.

    Attributes:
        repositories: List of discovered repositories
        scan_duration: Time taken to scan in seconds
        total_directories_scanned: Total number of directories checked
        errors: List of error messages encountered during scan
        skipped_paths: Paths that were skipped (e.g., permission denied)
    """

    repositories: List[Repository] = field(default_factory=list)
    scan_duration: float = 0.0
    total_directories_scanned: int = 0
    errors: List[str] = field(default_factory=list)
    skipped_paths: List[str] = field(default_factory=list)

    @property
    def repository_count(self) -> int:
        """Number of repositories found."""
        return len(self.repositories)

    @property
    def has_errors(self) -> bool:
        """Check if any errors occurred during scan."""
        return len(self.errors) > 0

    @property
    def success(self) -> bool:
        """Check if scan was successful (found at least one repo, no critical errors)."""
        return self.repository_count > 0 and not self.has_errors


@dataclass
class PullResult:
    """
    Result of a git pull operation on a single repository.

    Attributes:
        repository: The repository that was operated on
        success: True if operation succeeded
        updated: True if changes were pulled (only if success=True)
        skipped: True if operation was skipped
        message: Human-readable message about the operation
        output: Raw output from git command
        error: Error message if operation failed
        duration: Time taken for the operation in seconds
    """

    repository: Repository
    success: bool = False
    updated: bool = False
    skipped: bool = False
    message: str = ""
    output: str = ""
    error: Optional[str] = None
    duration: float = 0.0

    @property
    def status(self) -> str:
        """
        Get the status of the operation.

        Returns:
            Status string: 'updated', 'up-to-date', 'skipped', or 'failed'
        """
        if self.skipped:
            return "skipped"
        if self.success:
            return "updated" if self.updated else "up-to-date"
        return "failed"

    @property
    def status_emoji(self) -> str:
        """Get an emoji representing the status."""
        if self.skipped:
            return "⊘"
        if self.success:
            return "✓"
        return "✗"


@dataclass
class Summary:
    """
    Overall execution summary for all operations.

    Attributes:
        total_repos: Total number of repositories processed
        successful: Number of successful operations
        failed: Number of failed operations
        skipped: Number of skipped operations
        up_to_date: Number of repositories already up-to-date
        updated: Number of repositories that were updated
        duration: Total execution time in seconds
        failed_repos: List of repository names that failed
    """

    total_repos: int = 0
    successful: int = 0
    failed: int = 0
    skipped: int = 0
    up_to_date: int = 0
    updated: int = 0
    duration: float = 0.0
    failed_repos: List[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        """
        Calculate success rate as a percentage.

        Returns:
            Success rate (0.0 to 100.0)
        """
        if self.total_repos == 0:
            return 0.0
        return (self.successful / self.total_repos) * 100.0

    @property
    def has_failures(self) -> bool:
        """Check if any operations failed."""
        return self.failed > 0

    def add_result(self, result: PullResult) -> None:
        """
        Add a pull result to the summary.

        Args:
            result: PullResult to add to summary
        """
        self.total_repos += 1

        if result.skipped:
            self.skipped += 1
        elif result.success:
            self.successful += 1
            if result.updated:
                self.updated += 1
            else:
                self.up_to_date += 1
        else:
            self.failed += 1
            self.failed_repos.append(result.repository.name)

