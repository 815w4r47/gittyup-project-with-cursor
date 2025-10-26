"""
Unit tests for utility functions.
"""

import time
from pathlib import Path

import pytest

from gittyup.utils import (
    Timer,
    format_duration,
    get_repository_name,
    is_git_repository,
    is_hidden_directory,
    should_skip_directory,
)


class TestIsGitRepository:
    """Tests for is_git_repository function."""

    def test_with_git_directory(self, temp_dir, create_git_repo):
        """Test with actual git repository."""
        repo_path = create_git_repo(temp_dir, "test-repo")
        assert is_git_repository(repo_path)

    def test_without_git_directory(self, temp_dir):
        """Test with non-git directory."""
        normal_dir = temp_dir / "normal-dir"
        normal_dir.mkdir()
        assert not is_git_repository(normal_dir)

    def test_with_file(self, temp_dir):
        """Test with file (not directory)."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")
        assert not is_git_repository(test_file)

    def test_with_nonexistent_path(self, temp_dir):
        """Test with path that doesn't exist."""
        nonexistent = temp_dir / "does-not-exist"
        assert not is_git_repository(nonexistent)


class TestFormatDuration:
    """Tests for format_duration function."""

    def test_format_seconds(self):
        """Test formatting seconds."""
        assert format_duration(1.23) == "1.23s"
        assert format_duration(45.6) == "45.60s"

    def test_format_minutes(self):
        """Test formatting minutes."""
        assert format_duration(75) == "1m 15s"
        assert format_duration(125) == "2m 5s"

    def test_format_hours(self):
        """Test formatting hours."""
        assert format_duration(3661) == "1h 1m"
        assert format_duration(7325) == "2h 2m"


class TestGetRepositoryName:
    """Tests for get_repository_name function."""

    def test_get_name(self):
        """Test getting repository name."""
        path = Path("/home/user/projects/my-repo")
        assert get_repository_name(path) == "my-repo"

    def test_get_name_complex_path(self):
        """Test with complex path."""
        path = Path("/var/www/html/projects/backend/api-service")
        assert get_repository_name(path) == "api-service"


class TestIsHiddenDirectory:
    """Tests for is_hidden_directory function."""

    def test_hidden_directory(self):
        """Test with hidden directory."""
        path = Path("/test/.hidden")
        assert is_hidden_directory(path)

    def test_normal_directory(self):
        """Test with normal directory."""
        path = Path("/test/normal")
        assert not is_hidden_directory(path)

    def test_git_directory(self):
        """Test with .git directory."""
        path = Path("/test/.git")
        assert is_hidden_directory(path)


class TestShouldSkipDirectory:
    """Tests for should_skip_directory function."""

    def test_skip_hidden_directory(self, temp_dir):
        """Test skipping hidden directory."""
        hidden_dir = temp_dir / ".hidden"
        hidden_dir.mkdir()
        should_skip, reason = should_skip_directory(hidden_dir)
        assert should_skip
        assert reason == "hidden"

    def test_skip_node_modules(self, temp_dir):
        """Test skipping node_modules."""
        node_modules = temp_dir / "node_modules"
        node_modules.mkdir()
        should_skip, reason = should_skip_directory(node_modules)
        assert should_skip
        assert "node_modules" in reason

    def test_skip_venv(self, temp_dir):
        """Test skipping venv."""
        venv = temp_dir / ".venv"
        venv.mkdir()
        should_skip, reason = should_skip_directory(venv)
        assert should_skip
        assert "hidden" in reason  # .venv is hidden

    def test_dont_skip_normal_directory(self, temp_dir):
        """Test not skipping normal directory."""
        normal_dir = temp_dir / "src"
        normal_dir.mkdir()
        should_skip, reason = should_skip_directory(normal_dir)
        assert not should_skip
        assert reason is None

    def test_skip_symlink_by_default(self, temp_dir):
        """Test skipping symlinks by default."""
        real_dir = temp_dir / "real"
        real_dir.mkdir()
        symlink = temp_dir / "link"
        symlink.symlink_to(real_dir)

        should_skip, reason = should_skip_directory(symlink, follow_symlinks=False)
        assert should_skip
        assert reason == "symlink"

    def test_follow_symlink_when_enabled(self, temp_dir):
        """Test following symlinks when enabled."""
        real_dir = temp_dir / "real"
        real_dir.mkdir()
        symlink = temp_dir / "link"
        symlink.symlink_to(real_dir)

        should_skip, reason = should_skip_directory(symlink, follow_symlinks=True)
        assert not should_skip


class TestTimer:
    """Tests for Timer context manager."""

    def test_timer_measures_time(self):
        """Test that timer measures elapsed time."""
        with Timer() as timer:
            time.sleep(0.1)

        assert timer.elapsed_seconds >= 0.1
        assert timer.elapsed_seconds < 0.2  # Should be quick

    def test_timer_formatted_output(self):
        """Test formatted output."""
        with Timer() as timer:
            time.sleep(0.1)

        formatted = timer.formatted
        assert "s" in formatted

    def test_timer_elapsed_property(self):
        """Test elapsed property."""
        with Timer() as timer:
            time.sleep(0.05)

        assert timer.elapsed >= 0.05
        assert timer.elapsed == timer.elapsed_seconds

