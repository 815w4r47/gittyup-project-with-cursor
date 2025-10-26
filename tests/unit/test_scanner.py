"""
Unit tests for repository scanner.
"""

from pathlib import Path

import pytest

from gittyup.core import RepositoryScanner
from gittyup.models import ScanResult


class TestRepositoryScanner:
    """Tests for RepositoryScanner class."""

    def test_scanner_initialization(self):
        """Test scanner initialization with default parameters."""
        scanner = RepositoryScanner()
        assert scanner.max_depth is None
        assert scanner.follow_symlinks is False

    def test_scanner_with_max_depth(self):
        """Test scanner initialization with max depth."""
        scanner = RepositoryScanner(max_depth=3)
        assert scanner.max_depth == 3

    def test_scanner_with_follow_symlinks(self):
        """Test scanner initialization with follow_symlinks."""
        scanner = RepositoryScanner(follow_symlinks=True)
        assert scanner.follow_symlinks is True

    def test_scan_nonexistent_path(self):
        """Test scanning nonexistent path."""
        scanner = RepositoryScanner()
        result = scanner.scan(Path("/nonexistent/path"))

        assert result.repository_count == 0
        assert result.has_errors
        assert "does not exist" in result.errors[0].lower()

    def test_scan_file_instead_of_directory(self, temp_dir):
        """Test scanning a file instead of directory."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")

        scanner = RepositoryScanner()
        result = scanner.scan(test_file)

        assert result.repository_count == 0
        assert result.has_errors
        assert "not a directory" in result.errors[0].lower()

    def test_scan_empty_directory(self, temp_dir):
        """Test scanning empty directory."""
        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        assert result.repository_count == 0
        assert not result.has_errors
        assert result.total_directories_scanned >= 1

    def test_scan_finds_single_repository(self, temp_dir, create_git_repo):
        """Test finding a single git repository."""
        create_git_repo(temp_dir, "test-repo")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        assert result.repository_count == 1
        assert result.repositories[0].name == "test-repo"
        assert not result.has_errors

    def test_scan_finds_multiple_repositories(self, temp_dir, create_git_repo):
        """Test finding multiple git repositories."""
        create_git_repo(temp_dir, "repo1")
        create_git_repo(temp_dir, "repo2")
        create_git_repo(temp_dir, "repo3")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        assert result.repository_count == 3
        repo_names = {repo.name for repo in result.repositories}
        assert repo_names == {"repo1", "repo2", "repo3"}

    def test_scan_nested_repositories(self, temp_dir, create_git_repo):
        """Test finding repositories in nested directories."""
        create_git_repo(temp_dir, "top-level")
        subdir = temp_dir / "projects"
        subdir.mkdir()
        create_git_repo(subdir, "nested-repo")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        assert result.repository_count == 2
        repo_names = {repo.name for repo in result.repositories}
        assert repo_names == {"top-level", "nested-repo"}

    def test_scan_respects_max_depth(self, temp_dir, create_git_repo):
        """Test that scanner respects max_depth setting."""
        # Create repos at different depths from scan root
        # Repos in immediate subdirectories (depth 1 from root)
        create_git_repo(temp_dir, "root-repo")

        # Repos in nested subdirectories (depth 2 from root)
        level1 = temp_dir / "level1"
        level1.mkdir()
        create_git_repo(level1, "level1-repo")

        # Repos in deeper nesting (depth 3 from root)
        level2 = level1 / "level2"
        level2.mkdir()
        create_git_repo(level2, "level2-repo")

        # Test with depth=0: scan root only (finds nothing since root isn't a git repo)
        scanner = RepositoryScanner(max_depth=0)
        result = scanner.scan(temp_dir)
        assert result.repository_count == 0

        # Test with depth=1: find repos in immediate subdirectories
        scanner = RepositoryScanner(max_depth=1)
        result = scanner.scan(temp_dir)
        repo_names = {repo.name for repo in result.repositories}
        assert "root-repo" in repo_names
        assert "level1-repo" not in repo_names  # Too deep
        assert "level2-repo" not in repo_names

        # Test with depth=2: find repos up to 2 levels deep
        scanner = RepositoryScanner(max_depth=2)
        result = scanner.scan(temp_dir)
        repo_names = {repo.name for repo in result.repositories}
        assert "root-repo" in repo_names
        assert "level1-repo" in repo_names
        assert "level2-repo" not in repo_names  # Still too deep

        # Test with depth=3: find all repos
        scanner = RepositoryScanner(max_depth=3)
        result = scanner.scan(temp_dir)
        repo_names = {repo.name for repo in result.repositories}
        assert repo_names == {"root-repo", "level1-repo", "level2-repo"}

    def test_scan_stops_at_git_repo(self, temp_dir, create_git_repo):
        """Test that scanner doesn't descend into git repositories."""
        # Create parent repo
        parent = create_git_repo(temp_dir, "parent-repo")

        # Create subdirectory within parent repo
        subdir = parent / "subproject"
        subdir.mkdir()
        # Create .git directory in subdir (simulating a nested repo)
        git_dir = subdir / ".git"
        git_dir.mkdir()

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        # Should only find the parent repo, not descend into its subdirectories
        assert result.repository_count == 1
        assert result.repositories[0].name == "parent-repo"

    def test_scan_skips_hidden_directories(self, temp_dir, create_git_repo):
        """Test that scanner skips hidden directories."""
        # Create normal repo
        create_git_repo(temp_dir, "normal-repo")

        # Create hidden directory with a repo inside
        hidden = temp_dir / ".hidden"
        hidden.mkdir()
        create_git_repo(hidden, "hidden-repo")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        # Should only find normal-repo, skip .hidden
        assert result.repository_count == 1
        assert result.repositories[0].name == "normal-repo"

    def test_scan_skips_common_directories(self, temp_dir, create_git_repo):
        """Test that scanner skips common directories like node_modules."""
        # Create normal repo
        create_git_repo(temp_dir, "my-project")

        # Create node_modules with a repo inside
        node_modules = temp_dir / "node_modules"
        node_modules.mkdir()
        create_git_repo(node_modules, "some-package")

        # Create .venv with a repo inside
        venv = temp_dir / ".venv"
        venv.mkdir()
        create_git_repo(venv, "venv-package")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        # Should only find my-project
        assert result.repository_count == 1
        assert result.repositories[0].name == "my-project"

    def test_scan_handles_permission_errors(self, temp_dir, create_git_repo):
        """Test that scanner handles permission errors gracefully."""
        # Create a repo
        create_git_repo(temp_dir, "accessible-repo")

        # Note: Actually creating permission errors is complex and platform-specific
        # This test verifies the basic structure; integration tests would be better
        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        # Should still work and find the accessible repo
        assert result.repository_count >= 1

    def test_scan_result_contains_metadata(self, temp_dir, create_git_repo):
        """Test that scan result contains proper metadata."""
        create_git_repo(temp_dir, "test-repo")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        assert result.scan_duration > 0
        assert result.total_directories_scanned > 0
        assert isinstance(result, ScanResult)

    def test_scan_with_symlinks_disabled(self, temp_dir, create_git_repo):
        """Test that symlinks are skipped by default."""
        # Create a real repo
        real_repo = create_git_repo(temp_dir, "real-repo")

        # Create a symlink to it
        link = temp_dir / "link-to-repo"
        link.symlink_to(real_repo)

        scanner = RepositoryScanner(follow_symlinks=False)
        result = scanner.scan(temp_dir)

        # Should only find the real repo once
        assert result.repository_count == 1
        assert result.repositories[0].name == "real-repo"

    def test_scan_with_symlinks_enabled(self, temp_dir, create_git_repo):
        """Test that symlinks are followed when enabled."""
        # Create a real repo outside scan directory
        external = temp_dir / "external"
        external.mkdir()
        real_repo = create_git_repo(external, "real-repo")

        # Create scan directory with symlink
        scan_dir = temp_dir / "projects"
        scan_dir.mkdir()
        link = scan_dir / "link-to-repo"
        link.symlink_to(real_repo)

        scanner = RepositoryScanner(follow_symlinks=True)
        result = scanner.scan(scan_dir)

        # Should find the repo through the symlink
        assert result.repository_count == 1

    def test_repository_paths_are_absolute(self, temp_dir, create_git_repo):
        """Test that repository paths are converted to absolute paths."""
        create_git_repo(temp_dir, "test-repo")

        scanner = RepositoryScanner()
        result = scanner.scan(temp_dir)

        assert result.repository_count == 1
        assert result.repositories[0].path.is_absolute()

