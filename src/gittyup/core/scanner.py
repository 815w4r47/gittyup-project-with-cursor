"""
Repository scanner for Gitty Up.

Scans directory trees to find git repositories.
"""

import logging
from pathlib import Path
from typing import List, Optional

from gittyup.models import Repository, ScanResult
from gittyup.utils import (
    Timer,
    get_repository_name,
    is_git_repository,
    should_skip_directory,
)

logger = logging.getLogger(__name__)


class RepositoryScanner:
    """
    Scans directory trees to find git repositories.

    The scanner recursively traverses directories, identifying git repositories
    by the presence of a .git directory. It respects depth limits, handles
    permission errors gracefully, and can optionally follow symbolic links.
    """

    def __init__(
        self,
        max_depth: Optional[int] = None,
        follow_symlinks: bool = False,
    ) -> None:
        """
        Initialize the repository scanner.

        Args:
            max_depth: Maximum directory depth to scan (None for unlimited)
            follow_symlinks: Whether to follow symbolic links
        """
        self.max_depth = max_depth
        self.follow_symlinks = follow_symlinks
        self._directories_scanned = 0
        self._errors: List[str] = []
        self._skipped_paths: List[str] = []

    def scan(self, root_path: Path) -> ScanResult:
        """
        Scan a directory tree for git repositories.

        Args:
            root_path: Root directory to start scanning from

        Returns:
            ScanResult containing discovered repositories and scan metadata
        """
        # Reset counters
        self._directories_scanned = 0
        self._errors = []
        self._skipped_paths = []

        # Ensure path is absolute
        root_path = root_path.resolve()

        # Validate root path
        if not root_path.exists():
            error_msg = f"Path does not exist: {root_path}"
            logger.error(error_msg)
            self._errors.append(error_msg)
            return ScanResult(
                repositories=[],
                scan_duration=0.0,
                total_directories_scanned=0,
                errors=self._errors,
                skipped_paths=self._skipped_paths,
            )

        if not root_path.is_dir():
            error_msg = f"Path is not a directory: {root_path}"
            logger.error(error_msg)
            self._errors.append(error_msg)
            return ScanResult(
                repositories=[],
                scan_duration=0.0,
                total_directories_scanned=0,
                errors=self._errors,
                skipped_paths=self._skipped_paths,
            )

        # Perform scan with timing
        repositories: List[Repository] = []
        with Timer() as timer:
            logger.info(f"Starting scan of {root_path}")
            repositories = self._scan_directory(root_path, depth=0)
            logger.info(
                f"Scan complete. Found {len(repositories)} repositories "
                f"in {timer.formatted}"
            )

        return ScanResult(
            repositories=repositories,
            scan_duration=timer.elapsed_seconds,
            total_directories_scanned=self._directories_scanned,
            errors=self._errors,
            skipped_paths=self._skipped_paths,
        )

    def _scan_directory(self, path: Path, depth: int) -> List[Repository]:
        """
        Recursively scan a directory for git repositories.

        Args:
            path: Directory to scan
            depth: Current depth in the directory tree

        Returns:
            List of discovered repositories
        """
        repositories: List[Repository] = []

        self._directories_scanned += 1

        # Check if this directory is a git repository
        # Do this before depth check so we catch repos at the max depth level
        if is_git_repository(path):
            logger.debug(f"Found git repository: {path}")
            repo = self._create_repository(path)
            repositories.append(repo)
            # Don't descend into subdirectories of a git repo
            return repositories

        # Check depth limit for descending into subdirectories
        if self.max_depth is not None and depth >= self.max_depth:
            logger.debug(f"Skipping subdirectories of {path}: depth limit reached ({depth})")
            return repositories

        # Scan subdirectories
        try:
            for item in path.iterdir():
                # Skip files
                if not item.is_dir():
                    continue

                # Check if we should skip this directory
                should_skip, reason = should_skip_directory(item, self.follow_symlinks)
                if should_skip:
                    logger.debug(f"Skipping {item}: {reason}")
                    self._skipped_paths.append(str(item))
                    continue

                # Recursively scan subdirectory
                try:
                    sub_repos = self._scan_directory(item, depth + 1)
                    repositories.extend(sub_repos)
                except PermissionError as e:
                    error_msg = f"Permission denied: {item}"
                    logger.warning(error_msg)
                    self._errors.append(error_msg)
                    self._skipped_paths.append(str(item))
                except OSError as e:
                    error_msg = f"Error accessing {item}: {e}"
                    logger.warning(error_msg)
                    self._errors.append(error_msg)
                    self._skipped_paths.append(str(item))

        except PermissionError as e:
            error_msg = f"Permission denied: {path}"
            logger.warning(error_msg)
            self._errors.append(error_msg)
            self._skipped_paths.append(str(path))
        except OSError as e:
            error_msg = f"Error scanning {path}: {e}"
            logger.error(error_msg)
            self._errors.append(error_msg)

        return repositories

    def _create_repository(self, path: Path) -> Repository:
        """
        Create a Repository object from a path.

        This is a basic implementation that just creates the repository
        object with minimal information. Full status information (branches,
        remotes, dirty status) will be populated later by other components.

        Args:
            path: Path to the repository

        Returns:
            Repository object
        """
        name = get_repository_name(path)
        return Repository(
            path=path,
            name=name,
            is_dirty=False,  # Will be populated later
            current_branch="",  # Will be populated later
            remotes=[],  # Will be populated later
            has_untracked=False,  # Will be populated later
            has_uncommitted=False,  # Will be populated later
            last_commit_date=None,  # Will be populated later
        )

