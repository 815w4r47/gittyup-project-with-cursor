"""
Repository manager for Gitty Up.

Coordinates scanning and git operations across repositories.
"""

import logging
from pathlib import Path
from typing import List, Optional

from gittyup.core.git_ops import GitOperations
from gittyup.core.scanner import RepositoryScanner
from gittyup.models import PullResult, Repository, ScanResult, Summary
from gittyup.utils import Timer

logger = logging.getLogger(__name__)


class RepositoryManager:
    """
    Manages repository discovery and operations.

    Coordinates between the scanner and git operations to provide
    a high-level interface for repository management.
    """

    def __init__(
        self,
        max_depth: Optional[int] = None,
        follow_symlinks: bool = False,
        timeout: int = 300,
        dry_run: bool = False,
        skip_dirty: bool = False,
    ) -> None:
        """
        Initialize the repository manager.

        Args:
            max_depth: Maximum scan depth
            follow_symlinks: Whether to follow symbolic links
            timeout: Timeout for git operations in seconds
            dry_run: If True, simulate operations
            skip_dirty: If True, skip repositories with uncommitted changes
        """
        self.scanner = RepositoryScanner(
            max_depth=max_depth,
            follow_symlinks=follow_symlinks,
        )
        self.git_ops = GitOperations(timeout=timeout, dry_run=dry_run)
        self.skip_dirty = skip_dirty

    def scan_and_pull(self, path: Path) -> tuple[ScanResult, List[PullResult], Summary]:
        """
        Scan for repositories and pull all of them.

        Args:
            path: Root path to scan

        Returns:
            Tuple of (scan_result, pull_results, summary)
        """
        with Timer() as timer:
            # Scan for repositories
            scan_result = self.scanner.scan(path)
            logger.info(f"Found {scan_result.repository_count} repositories")

            if scan_result.repository_count == 0:
                logger.warning("No repositories found")
                return scan_result, [], Summary()

            # Get full status for each repository
            repositories = self._enrich_repositories(scan_result.repositories)

            # Pull all repositories
            pull_results = self._pull_all(repositories)

            # Create summary
            summary = self._create_summary(pull_results)
            summary.duration = timer.elapsed

        return scan_result, pull_results, summary

    def _enrich_repositories(self, repositories: List[Repository]) -> List[Repository]:
        """
        Enrich repositories with full git status.

        Args:
            repositories: List of repositories with basic info

        Returns:
            List of repositories with full status information
        """
        enriched = []
        for repo in repositories:
            try:
                # Get full status
                full_repo = self.git_ops.get_repository_status(repo.path)
                enriched.append(full_repo)
                logger.debug(
                    f"{full_repo.name}: branch={full_repo.current_branch}, "
                    f"dirty={full_repo.is_dirty}, remotes={len(full_repo.remotes)}"
                )
            except Exception as e:
                logger.warning(f"Could not get status for {repo.name}: {e}")
                # Use the basic repo info we have
                enriched.append(repo)

        return enriched

    def _pull_all(self, repositories: List[Repository]) -> List[PullResult]:
        """
        Execute pull on all repositories.

        Args:
            repositories: List of repositories to pull

        Returns:
            List of pull results
        """
        results = []
        total = len(repositories)

        for i, repo in enumerate(repositories, 1):
            logger.info(f"[{i}/{total}] Pulling {repo.name}...")
            try:
                result = self.git_ops.pull(repo, skip_dirty=self.skip_dirty)
                results.append(result)

                # Log result
                if result.success:
                    if result.skipped:
                        logger.info(f"{repo.name}: Skipped - {result.message}")
                    elif result.updated:
                        logger.info(f"{repo.name}: Updated")
                    else:
                        logger.info(f"{repo.name}: Already up to date")
                else:
                    logger.error(f"{repo.name}: Failed - {result.error}")

            except Exception as e:
                logger.exception(f"Unexpected error pulling {repo.name}")
                # Create a failure result
                results.append(
                    PullResult(
                        repository=repo,
                        success=False,
                        updated=False,
                        skipped=False,
                        message="Unexpected error",
                        output="",
                        error=str(e),
                        duration=0.0,
                    )
                )

        return results

    def _create_summary(self, results: List[PullResult]) -> Summary:
        """
        Create summary from pull results.

        Args:
            results: List of pull results

        Returns:
            Summary object
        """
        summary = Summary()
        for result in results:
            summary.add_result(result)

        return summary

    def scan_only(self, path: Path) -> tuple[ScanResult, List[Repository]]:
        """
        Scan for repositories without pulling.

        Args:
            path: Root path to scan

        Returns:
            Tuple of (scan_result, enriched_repositories)
        """
        scan_result = self.scanner.scan(path)

        if scan_result.repository_count == 0:
            return scan_result, []

        # Enrich with status information
        repositories = self._enrich_repositories(scan_result.repositories)

        return scan_result, repositories

    def pull_repositories(
        self, repositories: List[Repository]
    ) -> tuple[List[PullResult], Summary]:
        """
        Pull a list of repositories.

        Args:
            repositories: List of repositories to pull

        Returns:
            Tuple of (pull_results, summary)
        """
        pull_results = self._pull_all(repositories)
        summary = self._create_summary(pull_results)
        return pull_results, summary

