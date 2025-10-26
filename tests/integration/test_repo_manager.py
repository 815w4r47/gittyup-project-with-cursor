"""
Integration tests for RepositoryManager.

These tests use real git repositories to test the full workflow.
"""

import pytest

from gittyup.core import RepositoryManager


class TestRepositoryManagerIntegration:
    """Integration tests for RepositoryManager."""

    def test_scan_and_pull_empty_directory(self, temp_dir):
        """Test scanning empty directory."""
        manager = RepositoryManager()
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 0
        assert len(pull_results) == 0
        assert summary.total_repos == 0

    def test_scan_and_pull_single_repo(self, temp_dir, create_git_repo):
        """Test scanning and pulling single repository."""
        repo_path = create_git_repo(temp_dir, "test-repo")

        manager = RepositoryManager()
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 1
        assert len(pull_results) == 1
        assert summary.total_repos == 1
        assert pull_results[0].repository.name == "test-repo"

    def test_scan_and_pull_multiple_repos(self, temp_dir, create_git_repo):
        """Test scanning and pulling multiple repositories."""
        create_git_repo(temp_dir, "repo1")
        create_git_repo(temp_dir, "repo2")
        create_git_repo(temp_dir, "repo3")

        manager = RepositoryManager()
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 3
        assert len(pull_results) == 3
        assert summary.total_repos == 3

        repo_names = {r.repository.name for r in pull_results}
        assert repo_names == {"repo1", "repo2", "repo3"}

    def test_scan_and_pull_with_depth_limit(self, temp_dir, create_git_repo):
        """Test scanning with depth limit."""
        create_git_repo(temp_dir, "root-repo")

        nested = temp_dir / "nested"
        nested.mkdir()
        create_git_repo(nested, "nested-repo")

        # Scan with depth limit
        manager = RepositoryManager(max_depth=1)
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        # Should only find root-repo
        assert scan_result.repository_count == 1
        assert pull_results[0].repository.name == "root-repo"

    def test_scan_and_pull_dry_run(self, temp_dir, create_git_repo):
        """Test scan and pull in dry-run mode."""
        create_git_repo(temp_dir, "test-repo")

        manager = RepositoryManager(dry_run=True)
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 1
        assert len(pull_results) == 1
        assert pull_results[0].success
        assert "DRY RUN" in pull_results[0].message

    def test_scan_and_pull_skip_dirty(self, temp_dir, create_git_repo):
        """Test skipping dirty repositories."""
        repo_path = create_git_repo(temp_dir, "dirty-repo")

        # Make repo dirty
        test_file = repo_path / "modified.txt"
        test_file.write_text("modified content")

        manager = RepositoryManager(skip_dirty=True)
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 1
        assert len(pull_results) == 1
        assert pull_results[0].skipped
        assert summary.skipped == 1

    def test_scan_only(self, temp_dir, create_git_repo):
        """Test scan-only mode without pulling."""
        create_git_repo(temp_dir, "repo1")
        create_git_repo(temp_dir, "repo2")

        manager = RepositoryManager()
        scan_result, repositories = manager.scan_only(temp_dir)

        assert scan_result.repository_count == 2
        assert len(repositories) == 2

        # Check that repositories have full status
        for repo in repositories:
            assert repo.current_branch != ""  # Should have branch info

    def test_pull_repositories(self, temp_dir, create_git_repo):
        """Test pulling a list of repositories."""
        repo1 = create_git_repo(temp_dir, "repo1")
        repo2 = create_git_repo(temp_dir, "repo2")

        manager = RepositoryManager()

        # First scan to get repositories
        _, repositories = manager.scan_only(temp_dir)

        # Then pull them
        pull_results, summary = manager.pull_repositories(repositories)

        assert len(pull_results) == 2
        assert summary.total_repos == 2

    def test_enrichment_adds_status_info(self, temp_dir, create_git_repo):
        """Test that enrichment adds full status information."""
        repo_path = create_git_repo(temp_dir, "test-repo")

        # Make repo dirty
        test_file = repo_path / "test.txt"
        test_file.write_text("new content")

        manager = RepositoryManager()
        _, repositories = manager.scan_only(temp_dir)

        assert len(repositories) == 1
        repo = repositories[0]

        # Should have full status
        assert repo.is_dirty  # Should detect modifications
        assert repo.current_branch in ["main", "master"]
        assert isinstance(repo.remotes, list)

    def test_nested_repositories(self, temp_dir, create_git_repo):
        """Test handling nested repository structures."""
        create_git_repo(temp_dir, "top-level")

        projects = temp_dir / "projects"
        projects.mkdir()
        create_git_repo(projects, "project1")

        subdir = projects / "subdir"
        subdir.mkdir()
        create_git_repo(subdir, "project2")

        manager = RepositoryManager()
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 3
        repo_names = {r.repository.name for r in pull_results}
        assert repo_names == {"top-level", "project1", "project2"}

    def test_summary_statistics(self, temp_dir, create_git_repo):
        """Test that summary contains correct statistics."""
        # Create clean repo
        create_git_repo(temp_dir, "clean-repo")

        # Create dirty repo
        dirty_path = create_git_repo(temp_dir, "dirty-repo")
        (dirty_path / "modified.txt").write_text("modified")

        manager = RepositoryManager(skip_dirty=True)
        _, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert summary.total_repos == 2
        assert summary.skipped >= 1  # At least the dirty repo
        assert summary.success_rate < 100  # Because one was skipped

    def test_repositories_without_remotes(self, temp_dir, create_git_repo):
        """Test handling repositories without remotes."""
        create_git_repo(temp_dir, "no-remote-repo")

        manager = RepositoryManager()
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        assert scan_result.repository_count == 1
        assert len(pull_results) == 1
        # Should be skipped due to no remotes
        assert pull_results[0].skipped
        assert "No remotes" in pull_results[0].message


@pytest.mark.integration
class TestRepositoryManagerFullWorkflow:
    """Full workflow integration tests."""

    def test_complete_workflow(self, temp_dir, create_git_repo):
        """Test complete workflow from scan to summary."""
        # Setup: Create multiple repos with different states
        clean_repo = create_git_repo(temp_dir, "clean-repo")
        dirty_repo = create_git_repo(temp_dir, "dirty-repo")
        nested_dir = temp_dir / "nested"
        nested_dir.mkdir()
        nested_repo = create_git_repo(nested_dir, "nested-repo")

        # Make one repo dirty
        (dirty_repo / "file.txt").write_text("modified")

        # Execute full workflow
        manager = RepositoryManager(skip_dirty=True)
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        # Verify scan results
        assert scan_result.repository_count == 3
        assert scan_result.scan_duration > 0
        assert not scan_result.has_errors

        # Verify pull results
        assert len(pull_results) == 3
        for result in pull_results:
            assert result.duration >= 0
            if result.repository.name == "dirty-repo":
                assert result.skipped

        # Verify summary
        assert summary.total_repos == 3
        assert summary.duration >= 0
        assert summary.skipped >= 1  # The dirty repo

    def test_error_handling_continues(self, temp_dir, create_git_repo):
        """Test that errors in one repo don't stop processing others."""
        repo1 = create_git_repo(temp_dir, "repo1")
        repo2 = create_git_repo(temp_dir, "repo2")

        manager = RepositoryManager()
        scan_result, pull_results, summary = manager.scan_and_pull(temp_dir)

        # All repos should be processed even if some fail
        assert len(pull_results) == 2
        assert summary.total_repos == 2

