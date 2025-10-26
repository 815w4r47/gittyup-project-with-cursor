"""
Unit tests for data models.
"""

from datetime import datetime
from pathlib import Path

import pytest

from gittyup.models import PullResult, Repository, ScanResult, Summary


class TestRepository:
    """Tests for Repository model."""

    def test_repository_creation(self):
        """Test basic repository creation."""
        repo = Repository(
            path=Path("/test/repo"),
            name="test-repo",
        )
        assert repo.name == "test-repo"
        assert repo.path == Path("/test/repo")
        assert not repo.is_dirty
        assert repo.remotes == []

    def test_repository_str(self):
        """Test string representation."""
        repo = Repository(
            path=Path("/test/repo"),
            name="test-repo",
        )
        assert str(repo) == "test-repo (/test/repo)"

    def test_repository_repr(self):
        """Test detailed representation."""
        repo = Repository(
            path=Path("/test/repo"),
            name="test-repo",
            is_dirty=True,
            current_branch="main",
        )
        assert "test-repo" in repr(repo)
        assert "is_dirty=True" in repr(repo)
        assert "branch='main'" in repr(repo)

    def test_repository_has_remotes(self):
        """Test has_remotes property."""
        repo = Repository(
            path=Path("/test/repo"),
            name="test-repo",
        )
        assert not repo.has_remotes

        repo.remotes = ["origin"]
        assert repo.has_remotes

    def test_repository_status_summary(self):
        """Test status_summary property."""
        repo = Repository(
            path=Path("/test/repo"),
            name="test-repo",
        )
        assert repo.status_summary == "clean"

        repo.is_dirty = True
        repo.has_uncommitted = True
        assert "uncommitted changes" in repo.status_summary

        repo.has_untracked = True
        assert "untracked files" in repo.status_summary


class TestScanResult:
    """Tests for ScanResult model."""

    def test_scan_result_empty(self):
        """Test empty scan result."""
        result = ScanResult()
        assert result.repository_count == 0
        assert not result.has_errors
        assert not result.success  # No repos found

    def test_scan_result_with_repositories(self):
        """Test scan result with repositories."""
        repos = [
            Repository(path=Path("/test/repo1"), name="repo1"),
            Repository(path=Path("/test/repo2"), name="repo2"),
        ]
        result = ScanResult(
            repositories=repos,
            scan_duration=1.5,
            total_directories_scanned=10,
        )
        assert result.repository_count == 2
        assert not result.has_errors
        assert result.success

    def test_scan_result_with_errors(self):
        """Test scan result with errors."""
        result = ScanResult(
            repositories=[Repository(path=Path("/test/repo1"), name="repo1")],
            errors=["Permission denied: /some/path"],
        )
        assert result.has_errors
        assert not result.success  # Has errors


class TestPullResult:
    """Tests for PullResult model."""

    def test_pull_result_success_updated(self):
        """Test successful pull with updates."""
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            success=True,
            updated=True,
            message="Updated from origin/main",
        )
        assert result.status == "updated"
        assert result.status_emoji == "✓"

    def test_pull_result_success_up_to_date(self):
        """Test successful pull with no updates."""
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            success=True,
            updated=False,
            message="Already up to date",
        )
        assert result.status == "up-to-date"
        assert result.status_emoji == "✓"

    def test_pull_result_skipped(self):
        """Test skipped operation."""
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            skipped=True,
            message="Skipped due to uncommitted changes",
        )
        assert result.status == "skipped"
        assert result.status_emoji == "⊘"

    def test_pull_result_failed(self):
        """Test failed operation."""
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            success=False,
            error="Network timeout",
        )
        assert result.status == "failed"
        assert result.status_emoji == "✗"


class TestSummary:
    """Tests for Summary model."""

    def test_summary_empty(self):
        """Test empty summary."""
        summary = Summary()
        assert summary.total_repos == 0
        assert summary.success_rate == 0.0
        assert not summary.has_failures

    def test_summary_success_rate(self):
        """Test success rate calculation."""
        summary = Summary(
            total_repos=10,
            successful=8,
            failed=2,
        )
        assert summary.success_rate == 80.0
        assert summary.has_failures

    def test_summary_add_result_success(self):
        """Test adding successful result."""
        summary = Summary()
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            success=True,
            updated=True,
        )
        summary.add_result(result)

        assert summary.total_repos == 1
        assert summary.successful == 1
        assert summary.updated == 1
        assert summary.failed == 0

    def test_summary_add_result_up_to_date(self):
        """Test adding up-to-date result."""
        summary = Summary()
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            success=True,
            updated=False,
        )
        summary.add_result(result)

        assert summary.total_repos == 1
        assert summary.successful == 1
        assert summary.up_to_date == 1
        assert summary.updated == 0

    def test_summary_add_result_skipped(self):
        """Test adding skipped result."""
        summary = Summary()
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            skipped=True,
        )
        summary.add_result(result)

        assert summary.total_repos == 1
        assert summary.skipped == 1
        assert summary.successful == 0

    def test_summary_add_result_failed(self):
        """Test adding failed result."""
        summary = Summary()
        repo = Repository(path=Path("/test/repo"), name="test-repo")
        result = PullResult(
            repository=repo,
            success=False,
            error="Timeout",
        )
        summary.add_result(result)

        assert summary.total_repos == 1
        assert summary.failed == 1
        assert summary.has_failures
        assert "test-repo" in summary.failed_repos

