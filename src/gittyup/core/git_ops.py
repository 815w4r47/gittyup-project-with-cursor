"""
Git operations for Gitty Up.

Handles git commands like status checking, pull operations, and repository state management.
"""

import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from gittyup.exceptions import (
    AuthenticationError,
    GitNotFoundError,
    MergeConflictError,
    NetworkError,
    NotAGitRepoError,
    PullFailedError,
    TimeoutError,
)
from gittyup.models import PullResult, Repository
from gittyup.utils import Timer, is_git_repository

logger = logging.getLogger(__name__)


class GitOperations:
    """
    Handles git operations on repositories.

    Provides methods for checking repository status, executing pulls,
    and managing repository state.
    """

    def __init__(self, timeout: int = 300, dry_run: bool = False) -> None:
        """
        Initialize git operations handler.

        Args:
            timeout: Timeout in seconds for git operations
            dry_run: If True, simulate operations without executing them
        """
        self.timeout = timeout
        self.dry_run = dry_run
        self._git_available: Optional[bool] = None

    def check_git_available(self) -> bool:
        """
        Check if git is installed and available.

        Returns:
            True if git is available, False otherwise

        Raises:
            GitNotFoundError: If git is not found
        """
        if self._git_available is not None:
            return self._git_available

        try:
            result = subprocess.run(
                ["git", "--version"],
                capture_output=True,
                timeout=5,
                check=True,
            )
            self._git_available = True
            logger.debug(f"Git available: {result.stdout.decode().strip()}")
            return True
        except FileNotFoundError:
            self._git_available = False
            raise GitNotFoundError(
                "Git is not installed or not in PATH",
                suggestion=(
                    "Install git:\n"
                    "  Ubuntu/Debian: sudo apt install git\n"
                    "  macOS: brew install git\n"
                    "  Windows: https://git-scm.com/download/win"
                ),
            )
        except subprocess.TimeoutExpired:
            self._git_available = False
            raise GitNotFoundError("Git command timed out")

    def get_repository_status(self, path: Path) -> Repository:
        """
        Get the full status of a git repository.

        Args:
            path: Path to the repository

        Returns:
            Repository object with full status information

        Raises:
            NotAGitRepoError: If path is not a git repository
        """
        if not is_git_repository(path):
            raise NotAGitRepoError(f"Not a git repository: {path}")

        name = path.name
        current_branch = self._get_current_branch(path)
        remotes = self._get_remotes(path)
        has_uncommitted = self._has_uncommitted_changes(path)
        has_untracked = self._has_untracked_files(path)
        last_commit_date = self._get_last_commit_date(path)

        return Repository(
            path=path,
            name=name,
            is_dirty=has_uncommitted or has_untracked,
            current_branch=current_branch,
            remotes=remotes,
            has_untracked=has_untracked,
            has_uncommitted=has_uncommitted,
            last_commit_date=last_commit_date,
        )

    def pull(self, repository: Repository, skip_dirty: bool = False) -> PullResult:
        """
        Execute git pull on a repository.

        Args:
            repository: Repository to pull
            skip_dirty: If True, skip repositories with uncommitted changes

        Returns:
            PullResult with operation outcome
        """
        with Timer() as timer:
            # Handle dry run
            if self.dry_run:
                return PullResult(
                    repository=repository,
                    success=True,
                    updated=False,
                    skipped=False,
                    message="[DRY RUN] Would execute: git pull --all",
                    output="",
                    error=None,
                    duration=timer.elapsed_seconds,
                )

            # Check if repo is dirty and should be skipped
            if skip_dirty and repository.is_dirty:
                logger.info(f"Skipping {repository.name}: repository is dirty")
                return PullResult(
                    repository=repository,
                    success=True,
                    updated=False,
                    skipped=True,
                    message=f"Skipped: {repository.status_summary}",
                    output="",
                    error=None,
                    duration=timer.elapsed_seconds,
                )

            # Check if repository has remotes
            if not repository.has_remotes:
                logger.warning(f"{repository.name}: No remotes configured")
                return PullResult(
                    repository=repository,
                    success=True,
                    updated=False,
                    skipped=True,
                    message="Skipped: No remotes configured",
                    output="",
                    error=None,
                    duration=timer.elapsed_seconds,
                )

            # Execute git pull
            try:
                result = subprocess.run(
                    ["git", "pull", "--all"],
                    cwd=repository.path,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )

                # Check for merge conflicts
                if "CONFLICT" in result.stdout or "Automatic merge failed" in result.stdout:
                    return self._create_conflict_result(repository, result, timer)

                # Check for authentication errors
                if self._is_auth_error(result.stderr):
                    return self._create_auth_error_result(repository, result, timer)

                # Check for network errors
                if self._is_network_error(result.stderr):
                    return self._create_network_error_result(repository, result, timer)

                # Check if pull was successful
                if result.returncode == 0:
                    updated = self._was_updated(result.stdout)
                    return PullResult(
                        repository=repository,
                        success=True,
                        updated=updated,
                        skipped=False,
                        message="Updated" if updated else "Already up to date",
                        output=result.stdout,
                        error=None,
                        duration=timer.elapsed_seconds,
                    )
                else:
                    # Pull failed
                    return PullResult(
                        repository=repository,
                        success=False,
                        updated=False,
                        skipped=False,
                        message="Pull failed",
                        output=result.stdout,
                        error=result.stderr,
                        duration=timer.elapsed_seconds,
                    )

            except subprocess.TimeoutExpired:
                logger.error(f"{repository.name}: Pull timed out after {self.timeout}s")
                return PullResult(
                    repository=repository,
                    success=False,
                    updated=False,
                    skipped=False,
                    message=f"Timeout after {self.timeout}s",
                    output="",
                    error=f"Operation timed out after {self.timeout} seconds",
                    duration=timer.elapsed_seconds,
                )
            except Exception as e:
                logger.exception(f"{repository.name}: Unexpected error during pull")
                return PullResult(
                    repository=repository,
                    success=False,
                    updated=False,
                    skipped=False,
                    message="Unexpected error",
                    output="",
                    error=str(e),
                    duration=timer.elapsed_seconds,
                )

    def _get_current_branch(self, path: Path) -> str:
        """Get the current branch name."""
        try:
            result = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            return result.stdout.strip()
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            logger.warning(f"Could not get current branch for {path}")
            return ""

    def _get_remotes(self, path: Path) -> List[str]:
        """Get list of configured remotes."""
        try:
            result = subprocess.run(
                ["git", "remote"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            remotes = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            return remotes
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            logger.warning(f"Could not get remotes for {path}")
            return []

    def _has_uncommitted_changes(self, path: Path) -> bool:
        """Check if repository has uncommitted changes."""
        try:
            # Check for staged and unstaged changes
            result = subprocess.run(
                ["git", "diff", "--quiet"],
                cwd=path,
                timeout=5,
            )
            has_unstaged = result.returncode != 0

            result = subprocess.run(
                ["git", "diff", "--cached", "--quiet"],
                cwd=path,
                timeout=5,
            )
            has_staged = result.returncode != 0

            return has_unstaged or has_staged
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout checking uncommitted changes for {path}")
            return False

    def _has_untracked_files(self, path: Path) -> bool:
        """Check if repository has untracked files."""
        try:
            result = subprocess.run(
                ["git", "ls-files", "--others", "--exclude-standard"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            return bool(result.stdout.strip())
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            logger.warning(f"Could not check untracked files for {path}")
            return False

    def _get_last_commit_date(self, path: Path) -> Optional[datetime]:
        """Get the date of the last commit."""
        try:
            result = subprocess.run(
                ["git", "log", "-1", "--format=%ci"],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=5,
                check=True,
            )
            date_str = result.stdout.strip()
            if date_str:
                # Parse git date format: "2025-10-26 10:30:00 -0700"
                return datetime.fromisoformat(date_str.rsplit(" ", 1)[0])
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError):
            logger.warning(f"Could not get last commit date for {path}")
        return None

    def _was_updated(self, output: str) -> bool:
        """Check if pull actually updated the repository."""
        up_to_date_messages = [
            "Already up to date",
            "Already up-to-date",
            "Bereits aktuell",  # German
            "Déjà à jour",  # French
        ]
        return not any(msg in output for msg in up_to_date_messages)

    def _is_auth_error(self, stderr: str) -> bool:
        """Check if error is authentication-related."""
        auth_patterns = [
            "Authentication failed",
            "Permission denied",
            "Could not read from remote repository",
            "fatal: unable to access",
            "403",
            "401",
        ]
        return any(pattern in stderr for pattern in auth_patterns)

    def _is_network_error(self, stderr: str) -> bool:
        """Check if error is network-related."""
        network_patterns = [
            "Could not resolve host",
            "Network is unreachable",
            "Connection timed out",
            "Connection refused",
            "Failed to connect",
            "Name or service not known",
        ]
        return any(pattern in stderr for pattern in network_patterns)

    def _create_conflict_result(
        self, repository: Repository, result: subprocess.CompletedProcess, timer: Timer
    ) -> PullResult:
        """Create result for merge conflict."""
        logger.warning(f"{repository.name}: Merge conflict detected")
        return PullResult(
            repository=repository,
            success=False,
            updated=False,
            skipped=False,
            message="Merge conflict detected",
            output=result.stdout,
            error="Merge conflicts must be resolved manually",
            duration=timer.elapsed_seconds,
        )

    def _create_auth_error_result(
        self, repository: Repository, result: subprocess.CompletedProcess, timer: Timer
    ) -> PullResult:
        """Create result for authentication error."""
        logger.error(f"{repository.name}: Authentication failed")
        return PullResult(
            repository=repository,
            success=False,
            updated=False,
            skipped=False,
            message="Authentication failed",
            output=result.stdout,
            error=result.stderr,
            duration=timer.elapsed_seconds,
        )

    def _create_network_error_result(
        self, repository: Repository, result: subprocess.CompletedProcess, timer: Timer
    ) -> PullResult:
        """Create result for network error."""
        logger.error(f"{repository.name}: Network error")
        return PullResult(
            repository=repository,
            success=False,
            updated=False,
            skipped=False,
            message="Network error",
            output=result.stdout,
            error=result.stderr,
            duration=timer.elapsed_seconds,
        )

