"""
Unit tests for git operations.
"""

import subprocess
from pathlib import Path
from unittest import mock

import pytest

from gittyup.core import GitOperations
from gittyup.exceptions import GitNotFoundError, NotAGitRepoError
from gittyup.models import Repository


class TestGitOperations:
    """Tests for GitOperations class."""

    def test_git_operations_initialization(self):
        """Test GitOperations initialization."""
        git_ops = GitOperations()
        assert git_ops.timeout == 300
        assert git_ops.dry_run is False

    def test_git_operations_with_custom_settings(self):
        """Test GitOperations with custom settings."""
        git_ops = GitOperations(timeout=600, dry_run=True)
        assert git_ops.timeout == 600
        assert git_ops.dry_run is True

    def test_check_git_available(self):
        """Test checking if git is available."""
        git_ops = GitOperations()
        # This should work if git is installed (which it is for tests)
        assert git_ops.check_git_available() is True

    def test_check_git_not_found(self):
        """Test error when git is not found."""
        git_ops = GitOperations()
        with mock.patch("subprocess.run") as mock_run:
            mock_run.side_effect = FileNotFoundError()
            with pytest.raises(GitNotFoundError):
                git_ops.check_git_available()

    def test_get_repository_status_not_git_repo(self, temp_dir):
        """Test getting status of non-git directory."""
        git_ops = GitOperations()
        with pytest.raises(NotAGitRepoError):
            git_ops.get_repository_status(temp_dir)

    def test_get_repository_status(self, temp_dir, create_git_repo):
        """Test getting repository status."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = git_ops.get_repository_status(repo_path)

        assert repo.name == "test-repo"
        assert repo.path == repo_path
        assert not repo.is_dirty  # Fresh repo should be clean
        assert repo.current_branch in ["main", "master"]  # Depends on git config
        assert isinstance(repo.remotes, list)

    def test_pull_dry_run(self, temp_dir, create_git_repo):
        """Test pull in dry-run mode."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations(dry_run=True)

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        result = git_ops.pull(repo, skip_dirty=False)

        assert result.success
        assert not result.updated
        assert not result.skipped
        assert "DRY RUN" in result.message

    def test_pull_skip_dirty_repo(self, temp_dir, create_git_repo):
        """Test skipping dirty repository."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=True,  # Mark as dirty
            current_branch="main",
            remotes=["origin"],
            has_uncommitted=True,
        )

        result = git_ops.pull(repo, skip_dirty=True)

        assert result.success
        assert not result.updated
        assert result.skipped
        assert "Skipped" in result.message

    def test_pull_no_remotes(self, temp_dir, create_git_repo):
        """Test pulling repository with no remotes."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=[],  # No remotes
        )

        result = git_ops.pull(repo, skip_dirty=False)

        assert result.success
        assert not result.updated
        assert result.skipped
        assert "No remotes" in result.message

    def test_pull_successful_up_to_date(self, temp_dir, create_git_repo):
        """Test successful pull that's already up to date."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to return "Already up to date"
        with mock.patch("subprocess.run") as mock_run:
            mock_run.return_value = mock.Mock(
                returncode=0,
                stdout="Already up to date.",
                stderr="",
            )

            result = git_ops.pull(repo, skip_dirty=False)

            assert result.success
            assert not result.updated
            assert not result.skipped
            assert "up to date" in result.message.lower()

    def test_pull_successful_with_updates(self, temp_dir, create_git_repo):
        """Test successful pull with updates."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to return update message
        with mock.patch("subprocess.run") as mock_run:
            mock_run.return_value = mock.Mock(
                returncode=0,
                stdout="Updating abc123..def456\nFast-forward\n file.py | 2 +-",
                stderr="",
            )

            result = git_ops.pull(repo, skip_dirty=False)

            assert result.success
            assert result.updated
            assert not result.skipped

    def test_pull_merge_conflict(self, temp_dir, create_git_repo):
        """Test pull with merge conflict."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to return conflict
        with mock.patch("subprocess.run") as mock_run:
            mock_run.return_value = mock.Mock(
                returncode=1,
                stdout="CONFLICT (content): Merge conflict in file.py",
                stderr="",
            )

            result = git_ops.pull(repo, skip_dirty=False)

            assert not result.success
            assert not result.updated
            assert "conflict" in result.message.lower()

    def test_pull_authentication_error(self, temp_dir, create_git_repo):
        """Test pull with authentication error."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to return auth error
        with mock.patch("subprocess.run") as mock_run:
            mock_run.return_value = mock.Mock(
                returncode=128,
                stdout="",
                stderr="fatal: Authentication failed",
            )

            result = git_ops.pull(repo, skip_dirty=False)

            assert not result.success
            assert "Authentication" in result.message

    def test_pull_network_error(self, temp_dir, create_git_repo):
        """Test pull with network error."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to return network error
        with mock.patch("subprocess.run") as mock_run:
            mock_run.return_value = mock.Mock(
                returncode=128,
                stdout="",
                stderr="fatal: Could not resolve host: github.com",
            )

            result = git_ops.pull(repo, skip_dirty=False)

            assert not result.success
            assert "Network" in result.message

    def test_pull_timeout(self, temp_dir, create_git_repo):
        """Test pull timeout."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations(timeout=1)

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to timeout
        with mock.patch("subprocess.run") as mock_run:
            mock_run.side_effect = subprocess.TimeoutExpired("git", 1)

            result = git_ops.pull(repo, skip_dirty=False)

            assert not result.success
            assert "Timeout" in result.message

    def test_pull_failure(self, temp_dir, create_git_repo):
        """Test pull failure."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        repo = Repository(
            path=repo_path,
            name="test-repo",
            is_dirty=False,
            current_branch="main",
            remotes=["origin"],
        )

        # Mock git pull to fail
        with mock.patch("subprocess.run") as mock_run:
            mock_run.return_value = mock.Mock(
                returncode=1,
                stdout="",
                stderr="error: unknown error",
            )

            result = git_ops.pull(repo, skip_dirty=False)

            assert not result.success
            assert result.error is not None

    def test_has_uncommitted_changes(self, temp_dir, create_git_repo):
        """Test detecting uncommitted changes."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        # Clean repo should have no uncommitted changes
        assert not git_ops._has_uncommitted_changes(repo_path)

        # Modify existing file (README.md was created by create_git_repo)
        readme = repo_path / "README.md"
        readme.write_text("modified content")

        # Should now have uncommitted changes
        assert git_ops._has_uncommitted_changes(repo_path)

    def test_has_untracked_files(self, temp_dir, create_git_repo):
        """Test detecting untracked files."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        git_ops = GitOperations()

        # Clean repo should have no untracked files
        assert not git_ops._has_untracked_files(repo_path)

        # Add an untracked file
        untracked = repo_path / "untracked.txt"
        untracked.write_text("untracked content")

        # Should now have untracked files
        assert git_ops._has_untracked_files(repo_path)

