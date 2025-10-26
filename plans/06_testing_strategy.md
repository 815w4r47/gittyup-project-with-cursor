# Testing Strategy

## 1. Testing Philosophy

### 1.1 Core Principles

1. **Test Early, Test Often**: Write tests alongside code
2. **Comprehensive Coverage**: Aim for >85% code coverage
3. **Fast Feedback**: Tests should run quickly
4. **Clear Purpose**: Each test should test one thing
5. **Maintainable**: Tests should be easy to understand and modify

### 1.2 Testing Pyramid

```
                    /\
                   /  \
                  /End \
                 /to End\
                /--------\
               /          \
              / Integration\
             /--------------\
            /                \
           /   Unit Tests     \
          /____________________\

         Unit Tests (70%)
         Integration Tests (20%)
         End-to-End Tests (10%)
```

## 2. Test Categories

### 2.1 Unit Tests

**Purpose**: Test individual components in isolation

**Coverage**: All modules should have unit tests
- `scanner.py`: Directory scanning logic
- `git_ops.py`: Git operations
- `config/`: Configuration loading and validation
- `models/`: Data model validation
- `utils/`: Utility functions

**Examples**:

```python
# Test scanner module
def test_is_git_repo():
    """Test git repository detection"""
    assert is_git_repo(Path("/tmp/test-repo/.git"))
    assert not is_git_repo(Path("/tmp/not-a-repo"))

def test_scanner_respects_depth_limit():
    """Test that scanner respects max depth"""
    scanner = RepositoryScanner(max_depth=2)
    repos = scanner.scan(test_root)
    # Verify no repos deeper than 2 levels
    for repo in repos:
        depth = len(repo.path.relative_to(test_root).parts)
        assert depth <= 2

def test_scanner_handles_permission_error():
    """Test scanner continues on permission error"""
    with mock.patch('pathlib.Path.iterdir') as mock_iter:
        mock_iter.side_effect = PermissionError()
        scanner = RepositoryScanner()
        result = scanner.scan(Path("/test"))
        assert len(result.errors) > 0
        assert "Permission" in result.errors[0]

# Test git operations
def test_git_pull_success():
    """Test successful git pull"""
    with mock.patch('subprocess.run') as mock_run:
        mock_run.return_value = CompletedProcess(
            args=["git", "pull"],
            returncode=0,
            stdout="Already up to date."
        )
        git_ops = GitOperations()
        result = git_ops.pull(mock_repo)
        assert result.success
        assert not result.updated

def test_git_pull_with_updates():
    """Test git pull that pulls changes"""
    with mock.patch('subprocess.run') as mock_run:
        mock_run.return_value = CompletedProcess(
            args=["git", "pull"],
            returncode=0,
            stdout="Updating abc123..def456\nFast-forward"
        )
        git_ops = GitOperations()
        result = git_ops.pull(mock_repo)
        assert result.success
        assert result.updated

def test_git_pull_timeout():
    """Test git pull timeout handling"""
    with mock.patch('subprocess.run') as mock_run:
        mock_run.side_effect = subprocess.TimeoutExpired("git", 300)
        git_ops = GitOperations(timeout=1)
        result = git_ops.pull(mock_repo)
        assert not result.success
        assert "timeout" in result.error.lower()

# Test configuration
def test_load_valid_config():
    """Test loading valid configuration"""
    config_data = {
        'depth': 5,
        'skip_dirty': True,
        'timeout': 600
    }
    config = Config(**config_data)
    assert config.depth == 5
    assert config.skip_dirty is True
    assert config.timeout == 600

def test_config_validation_invalid_depth():
    """Test config validation rejects invalid depth"""
    with pytest.raises(ValidationError):
        Config(depth=-1)

def test_config_merge_cli_overrides():
    """Test that CLI options override config file"""
    file_config = Config(depth=5, timeout=300)
    cli_config = Config(depth=10)
    merged = merge_configs(file_config, cli_config)
    assert merged.depth == 10
    assert merged.timeout == 300

# Test models
def test_repository_model():
    """Test Repository model creation"""
    repo = Repository(
        path=Path("/test/repo"),
        name="test-repo",
        is_dirty=False,
        current_branch="main",
        remotes=["origin"]
    )
    assert str(repo) == "test-repo (/test/repo)"
    assert not repo.is_dirty

def test_pull_result_status():
    """Test PullResult status property"""
    success_result = PullResult(
        repository=mock_repo,
        success=True,
        updated=True
    )
    assert success_result.status == "updated"
    
    uptodate_result = PullResult(
        repository=mock_repo,
        success=True,
        updated=False
    )
    assert uptodate_result.status == "up-to-date"
    
    fail_result = PullResult(
        repository=mock_repo,
        success=False
    )
    assert fail_result.status == "failed"
```

### 2.2 Integration Tests

**Purpose**: Test interaction between components

**Coverage**: Key workflows and component integration
- Scanner + Git operations
- CLI + Core logic
- Configuration + Execution
- Error handling across components

**Examples**:

```python
def test_scan_and_pull_workflow():
    """Test complete scan and pull workflow"""
    # Setup test repositories
    test_dir = setup_test_repos(3)
    
    # Execute workflow
    scanner = RepositoryScanner()
    repos = scanner.scan(test_dir)
    
    git_ops = GitOperations()
    results = [git_ops.pull(repo) for repo in repos]
    
    # Verify
    assert len(repos) == 3
    assert all(r.success for r in results)

def test_config_affects_execution():
    """Test that configuration affects execution"""
    test_dir = setup_test_repos(5)
    
    # With depth limit
    config = Config(max_depth=2)
    scanner = RepositoryScanner(config=config)
    repos = scanner.scan(test_dir)
    
    # Verify depth respected
    for repo in repos:
        depth = len(repo.path.relative_to(test_dir).parts)
        assert depth <= 2

def test_skip_dirty_repos():
    """Test that dirty repos are skipped when configured"""
    test_dir = setup_test_repos(3)
    make_repo_dirty(test_dir / "repo1")
    
    config = Config(skip_dirty=True)
    orchestrator = Orchestrator(config=config)
    
    results = orchestrator.run(test_dir)
    
    # Verify dirty repo was skipped
    dirty_result = next(r for r in results if r.repository.name == "repo1")
    assert dirty_result.skipped

def test_error_in_one_repo_continues():
    """Test that error in one repo doesn't stop others"""
    test_dir = setup_test_repos(3)
    
    # Make middle repo fail
    corrupt_repo(test_dir / "repo2")
    
    orchestrator = Orchestrator()
    results = orchestrator.run(test_dir)
    
    # Verify all repos were processed
    assert len(results) == 3
    assert results[0].success
    assert not results[1].success
    assert results[2].success

def test_cli_to_core_integration():
    """Test CLI properly invokes core logic"""
    runner = CliRunner()
    test_dir = setup_test_repos(2)
    
    result = runner.invoke(cli, [str(test_dir)])
    
    assert result.exit_code == 0
    assert "2 repositories" in result.output
```

### 2.3 End-to-End Tests

**Purpose**: Test complete user workflows with real git operations

**Coverage**: Real-world scenarios
- First-time user workflow
- Multi-repository projects
- Error recovery scenarios
- Different platform behaviors

**Examples**:

```python
def test_complete_user_workflow():
    """Test complete workflow as user would use it"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Setup: Create real git repos
        repo1 = create_real_git_repo(tmpdir, "project1")
        repo2 = create_real_git_repo(tmpdir, "project2")
        
        # Add remotes and commit
        setup_git_remote(repo1)
        setup_git_remote(repo2)
        
        # Execute gittyup
        runner = CliRunner()
        result = runner.invoke(cli, [tmpdir, "--verbose"])
        
        # Verify
        assert result.exit_code == 0
        assert "project1" in result.output
        assert "project2" in result.output
        assert "✓" in result.output  # Success symbol

def test_dirty_repo_warning():
    """Test that dirty repos show warnings"""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = create_real_git_repo(tmpdir, "dirty-project")
        setup_git_remote(repo)
        
        # Make it dirty
        (repo / "test.txt").write_text("uncommitted change")
        
        runner = CliRunner()
        result = runner.invoke(cli, [tmpdir])
        
        assert result.exit_code == 0
        assert "uncommitted changes" in result.output.lower()

def test_network_failure_handling():
    """Test handling of network failures"""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = create_real_git_repo(tmpdir, "remote-project")
        
        # Set invalid remote
        subprocess.run(
            ["git", "remote", "add", "origin", "https://invalid.example.com/repo.git"],
            cwd=repo
        )
        
        runner = CliRunner()
        result = runner.invoke(cli, [tmpdir])
        
        # Should not crash, should show error
        assert result.exit_code == 0  # Graceful handling
        assert "failed" in result.output.lower() or "error" in result.output.lower()

def test_config_file_loading():
    """Test that config files are loaded and applied"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create config file
        config_path = Path(tmpdir) / ".gittyup.yml"
        config_path.write_text("""
        depth: 3
        skip_dirty: true
        verbose: true
        """)
        
        # Create repos
        create_real_git_repo(tmpdir, "project")
        
        # Run from directory with config
        runner = CliRunner()
        result = runner.invoke(cli, [tmpdir])
        
        # Config should be applied (hard to verify directly in E2E)
        assert result.exit_code == 0
```

### 2.4 Performance Tests

**Purpose**: Ensure acceptable performance at scale

**Examples**:

```python
def test_scan_performance():
    """Test scanning performance with many directories"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create 100 directories, 10 git repos
        for i in range(100):
            (Path(tmpdir) / f"dir{i}").mkdir()
        for i in range(10):
            create_real_git_repo(tmpdir, f"repo{i}")
        
        # Measure scan time
        start = time.time()
        scanner = RepositoryScanner()
        repos = scanner.scan(Path(tmpdir))
        duration = time.time() - start
        
        assert len(repos) == 10
        assert duration < 5.0  # Should complete in under 5 seconds

def test_pull_performance():
    """Test pulling performance with multiple repos"""
    with tempfile.TemporaryDirectory() as tmpdir:
        repos = [create_real_git_repo(tmpdir, f"repo{i}") for i in range(20)]
        for repo in repos:
            setup_git_remote(repo)
        
        # Measure pull time
        start = time.time()
        runner = CliRunner()
        result = runner.invoke(cli, [tmpdir])
        duration = time.time() - start
        
        assert result.exit_code == 0
        assert duration < 30.0  # 20 repos in under 30 seconds

def test_memory_usage():
    """Test memory usage remains reasonable"""
    import tracemalloc
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create 50 repos
        for i in range(50):
            create_real_git_repo(tmpdir, f"repo{i}")
        
        tracemalloc.start()
        
        scanner = RepositoryScanner()
        repos = scanner.scan(Path(tmpdir))
        
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # Peak memory should be under 100MB
        assert peak < 100 * 1024 * 1024
```

## 3. Test Organization

### 3.1 Directory Structure

```
tests/
├── __init__.py
├── conftest.py                 # Shared fixtures
├── unit/
│   ├── __init__.py
│   ├── test_scanner.py
│   ├── test_git_ops.py
│   ├── test_config.py
│   ├── test_models.py
│   └── test_utils.py
├── integration/
│   ├── __init__.py
│   ├── test_workflows.py
│   ├── test_cli_integration.py
│   └── test_error_handling.py
├── e2e/
│   ├── __init__.py
│   ├── test_user_workflows.py
│   └── test_platform_specific.py
├── performance/
│   ├── __init__.py
│   ├── test_scan_performance.py
│   └── test_pull_performance.py
└── fixtures/
    ├── sample_configs/
    │   ├── valid.yml
    │   ├── invalid.yml
    │   └── minimal.yml
    └── test_repos/
        └── (git repos for testing)
```

### 3.2 Shared Fixtures (`conftest.py`)

```python
import pytest
from pathlib import Path
import tempfile
import subprocess

@pytest.fixture
def temp_dir():
    """Provide a temporary directory"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

@pytest.fixture
def mock_repo():
    """Provide a mock Repository object"""
    return Repository(
        path=Path("/test/repo"),
        name="test-repo",
        is_dirty=False,
        current_branch="main",
        remotes=["origin"],
        has_untracked=False,
        has_uncommitted=False
    )

@pytest.fixture
def create_git_repo():
    """Factory fixture for creating git repos"""
    def _create(base_path: Path, name: str) -> Path:
        repo_path = base_path / name
        repo_path.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init"], cwd=repo_path, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=repo_path,
            check=True
        )
        subprocess.run(
            ["git", "config", "user.name", "Test User"],
            cwd=repo_path,
            check=True
        )
        # Initial commit
        (repo_path / "README.md").write_text(f"# {name}")
        subprocess.run(["git", "add", "."], cwd=repo_path, check=True)
        subprocess.run(
            ["git", "commit", "-m", "Initial commit"],
            cwd=repo_path,
            check=True
        )
        return repo_path
    return _create

@pytest.fixture
def test_repos(temp_dir, create_git_repo):
    """Create multiple test repositories"""
    repos = []
    for i in range(3):
        repo = create_git_repo(temp_dir, f"repo{i}")
        repos.append(repo)
    return repos

@pytest.fixture
def sample_config():
    """Provide a sample configuration"""
    return Config(
        max_depth=5,
        skip_dirty=True,
        timeout=300,
        verbose=1
    )
```

## 4. Testing Tools and Libraries

### 4.1 Core Testing Tools

```python
# requirements-dev.txt
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-mock>=3.11.1
pytest-timeout>=2.1.0
pytest-xdist>=3.3.1  # Parallel test execution
```

### 4.2 Additional Tools

```python
# For mocking
unittest.mock

# For CLI testing
click.testing.CliRunner

# For temporary file handling
tempfile
shutil

# For subprocess mocking
subprocess (with mock)
```

## 5. Test Execution

### 5.1 Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=gittyup --cov-report=html

# Run specific category
pytest tests/unit/
pytest tests/integration/

# Run specific test file
pytest tests/unit/test_scanner.py

# Run specific test
pytest tests/unit/test_scanner.py::test_is_git_repo

# Run with verbosity
pytest -v

# Run in parallel
pytest -n auto

# Run with output
pytest -s
```

### 5.2 Coverage Requirements

```ini
# .coveragerc or pyproject.toml
[coverage:run]
source = src/gittyup
omit = 
    */tests/*
    */venv/*
    */__pycache__/*

[coverage:report]
fail_under = 85
show_missing = True
skip_covered = False

exclude_lines =
    pragma: no cover
    def __repr__
    raise AssertionError
    raise NotImplementedError
    if __name__ == .__main__.:
    if TYPE_CHECKING:
```

### 5.3 Continuous Integration

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
        python-version: ['3.8', '3.9', '3.10', '3.11', '3.12']
    
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -e ".[dev]"
    - name: Run tests
      run: pytest --cov --cov-report=xml
    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

## 6. Test Data Management

### 6.1 Test Fixtures

Create realistic test data:

```python
# tests/fixtures/setup.py
def setup_test_project():
    """Create a realistic test project structure"""
    structure = {
        "projects/": {
            "backend/": {"git": True, "dirty": False},
            "frontend/": {"git": True, "dirty": True},
            "docs/": {"git": False},
            "tools/": {
                "cli/": {"git": True, "dirty": False},
                "lib/": {"git": True, "dirty": False},
            }
        }
    }
    return create_structure(structure)
```

### 6.2 Mock Data

```python
# tests/mocks.py
MOCK_GIT_STATUS_CLEAN = ""
MOCK_GIT_STATUS_DIRTY = "M  file.py\n?? newfile.txt"
MOCK_GIT_PULL_SUCCESS = "Already up to date."
MOCK_GIT_PULL_UPDATED = """
Updating abc123..def456
Fast-forward
 file.py | 10 +++++-----
 1 file changed, 5 insertions(+), 5 deletions(-)
"""
MOCK_GIT_PULL_ERROR = "fatal: unable to access: Connection refused"
```

## 7. Testing Best Practices

### 7.1 Test Naming

```python
# Good
def test_scanner_finds_git_repositories()
def test_pull_succeeds_with_clean_repo()
def test_config_validation_rejects_negative_depth()

# Bad
def test_1()
def test_scanner()
def test_stuff()
```

### 7.2 Test Structure (AAA Pattern)

```python
def test_example():
    # Arrange: Set up test data and conditions
    scanner = RepositoryScanner(max_depth=3)
    test_path = Path("/test")
    
    # Act: Execute the code being tested
    result = scanner.scan(test_path)
    
    # Assert: Verify the results
    assert len(result.repositories) > 0
    assert result.errors == []
```

### 7.3 Test Independence

Each test should:
- Be independent of other tests
- Not rely on execution order
- Clean up after itself
- Not modify global state

### 7.4 Meaningful Assertions

```python
# Good
assert len(repos) == 3, "Should find exactly 3 repositories"
assert result.success, f"Operation failed: {result.error}"

# Bad
assert repos
assert result
```

## 8. Debugging Tests

### 8.1 Running Failed Tests

```bash
# Run only failed tests
pytest --lf

# Run failed tests first
pytest --ff

# Show local variables on failure
pytest -l

# Drop into debugger on failure
pytest --pdb
```

### 8.2 Test Output

```python
# Print debug output (with -s flag)
def test_with_debug():
    print(f"Debug: value = {value}")
    assert value == expected
```

## 9. Test Documentation

Each test should have a clear docstring:

```python
def test_scanner_respects_depth_limit():
    """
    Test that RepositoryScanner respects max_depth configuration.
    
    Given: A directory tree with repos at various depths
    When: Scanning with max_depth=2
    Then: Only repositories at depth <= 2 are returned
    """
    # test implementation
```

## 10. Quality Gates

Before merging:
- ✓ All tests must pass
- ✓ Coverage must be >= 85%
- ✓ No linter errors
- ✓ Type checking passes
- ✓ All new code has tests

Automated in CI/CD pipeline.

