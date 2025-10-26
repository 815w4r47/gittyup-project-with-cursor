# Error Handling Strategy

## 1. Error Handling Philosophy

### 1.1 Core Principles

1. **Fail Gracefully**: Never crash the entire operation due to one failure
2. **Clear Communication**: Provide actionable error messages
3. **Context Preservation**: Include relevant context in errors
4. **Recovery Guidance**: Suggest solutions when possible
5. **Logging**: Log all errors for debugging

### 1.2 Error Categories

```
┌─────────────────────────────────────────────────┐
│              Application Errors                 │
├─────────────────────────────────────────────────┤
│ ┌─────────────┐ ┌──────────────┐ ┌───────────┐│
│ │  User Input │ │  Git Errors  │ │  System   ││
│ │   Errors    │ │              │ │  Errors   ││
│ └─────────────┘ └──────────────┘ └───────────┘│
│ ┌─────────────┐ ┌──────────────┐ ┌───────────┐│
│ │ Config      │ │  Network     │ │  Unknown  ││
│ │ Errors      │ │  Errors      │ │  Errors   ││
│ └─────────────┘ └──────────────┘ └───────────┘│
└─────────────────────────────────────────────────┘
```

## 2. Exception Hierarchy

```python
GittyUpError (Base Exception)
├── ConfigError
│   ├── InvalidConfigError
│   ├── ConfigFileNotFoundError
│   └── ConfigValidationError
├── ScanError
│   ├── InvalidPathError
│   ├── PermissionError
│   └── DepthLimitExceededError
├── GitOperationError
│   ├── GitNotFoundError
│   ├── NotAGitRepoError
│   ├── PullFailedError
│   ├── TimeoutError
│   ├── AuthenticationError
│   ├── NetworkError
│   └── DirtyRepoError
└── ValidationError
    ├── InvalidPathError
    ├── InvalidPatternError
    └── InvalidOptionError
```

## 3. Error Handling by Component

### 3.1 CLI Layer

**Responsibility**: Catch all exceptions and present to user

```python
@click.command()
def main():
    try:
        # Execute main logic
        result = orchestrator.run()
        display_results(result)
    except ConfigError as e:
        console.print(f"[red]Configuration error:[/red] {e}")
        console.print(f"[yellow]Fix:[/yellow] {e.suggestion}")
        sys.exit(1)
    except ScanError as e:
        console.print(f"[red]Scan error:[/red] {e}")
        sys.exit(2)
    except GitOperationError as e:
        console.print(f"[red]Git operation failed:[/red] {e}")
        sys.exit(3)
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"[red]Unexpected error:[/red] {e}")
        logger.exception("Unexpected error occurred")
        console.print("[yellow]Please report this bug[/yellow]")
        sys.exit(99)
```

**Error Codes**:
- 0: Success
- 1: Configuration error
- 2: Scan error
- 3: Git operation error
- 99: Unexpected error
- 130: User cancelled

### 3.2 Scanner Module

**Strategy**: Continue scanning despite errors

```python
def scan_directory(path: Path) -> ScanResult:
    repositories = []
    errors = []
    
    for subdir in path.iterdir():
        try:
            if is_git_repo(subdir):
                repo = create_repository(subdir)
                repositories.append(repo)
        except PermissionError as e:
            # Log and continue
            errors.append(f"Permission denied: {subdir}")
            logger.warning(f"Cannot access {subdir}: {e}")
        except Exception as e:
            # Log and continue
            errors.append(f"Error scanning {subdir}: {e}")
            logger.error(f"Unexpected error in {subdir}", exc_info=True)
    
    return ScanResult(repositories, errors)
```

**Error Handling**:
- PermissionError → Log warning, skip directory
- SymlinkLoop → Log warning, skip directory
- OSError → Log error, skip directory
- All errors collected in ScanResult

### 3.3 Git Operations Module

**Strategy**: Isolate failures per repository

```python
def pull_repository(repo: Repository, config: Config) -> PullResult:
    try:
        # Check if repo is dirty
        if repo.is_dirty and config.skip_dirty:
            return PullResult(
                repo=repo,
                success=True,
                skipped=True,
                message="Skipped (uncommitted changes)"
            )
        
        # Execute git pull with timeout
        result = subprocess.run(
            ["git", "pull", "--all"],
            cwd=repo.path,
            capture_output=True,
            timeout=config.timeout,
            text=True
        )
        
        if result.returncode == 0:
            updated = "Already up to date" not in result.stdout
            return PullResult(
                repo=repo,
                success=True,
                updated=updated,
                message=result.stdout
            )
        else:
            return PullResult(
                repo=repo,
                success=False,
                error=result.stderr,
                message="Pull failed"
            )
            
    except subprocess.TimeoutExpired:
        return PullResult(
            repo=repo,
            success=False,
            error="Operation timed out",
            message=f"Timeout after {config.timeout}s"
        )
    except Exception as e:
        logger.exception(f"Error pulling {repo.name}")
        return PullResult(
            repo=repo,
            success=False,
            error=str(e),
            message="Unexpected error"
        )
```

**Error Handling**:
- Non-zero exit code → Failed PullResult
- Timeout → Failed PullResult with timeout message
- Network errors → Failed PullResult with network message
- Auth errors → Failed PullResult with auth hint
- All exceptions caught and converted to results

### 3.4 Configuration Module

**Strategy**: Fail fast with clear messages

```python
def load_config(path: Path) -> Config:
    try:
        with open(path) as f:
            data = yaml.safe_load(f)
    except FileNotFoundError:
        raise ConfigFileNotFoundError(
            f"Configuration file not found: {path}",
            suggestion="Create a .gittyup.yml file or use default config"
        )
    except yaml.YAMLError as e:
        raise InvalidConfigError(
            f"Invalid YAML in config file: {e}",
            suggestion="Check YAML syntax at https://yamllint.com"
        )
    
    try:
        config = Config(**data)
        return config
    except ValidationError as e:
        raise ConfigValidationError(
            f"Invalid configuration: {e}",
            suggestion="Check documentation for valid options"
        )
```

**Error Handling**:
- Missing file → Clear error, suggest defaults
- Invalid YAML → Point to syntax checker
- Validation errors → List invalid fields
- All errors include suggestions

## 4. Specific Error Scenarios

### 4.1 Git Not Installed

**Detection**: Try running `git --version`

**Handling**:
```python
def check_git_available():
    try:
        subprocess.run(
            ["git", "--version"],
            capture_output=True,
            check=True
        )
    except FileNotFoundError:
        raise GitNotFoundError(
            "Git is not installed or not in PATH",
            suggestion=(
                "Install git:\n"
                "  Ubuntu/Debian: sudo apt install git\n"
                "  macOS: brew install git\n"
                "  Windows: https://git-scm.com/download/win"
            )
        )
```

**User Experience**:
```
❌ Error: Git is not installed or not in PATH

💡 Solution:
Install git:
  Ubuntu/Debian: sudo apt install git
  macOS: brew install git
  Windows: https://git-scm.com/download/win
```

### 4.2 No Repositories Found

**Handling**:
```python
if len(repositories) == 0:
    console.print("[yellow]No git repositories found[/yellow]")
    console.print(f"Searched in: {config.target_path}")
    if config.max_depth:
        console.print(f"Max depth: {config.max_depth}")
        console.print("[dim]Try increasing depth with --depth[/dim]")
    sys.exit(0)
```

**User Experience**:
```
⚠️  No git repositories found
Searched in: /home/user/projects
Max depth: 3
💡 Try increasing depth with --depth
```

### 4.3 Permission Denied

**Handling**: Log and continue

```python
try:
    for item in path.iterdir():
        # ... scan logic
except PermissionError:
    logger.warning(f"Permission denied: {path}")
    console.print(f"[yellow]⚠️  Skipped (no permission):[/yellow] {path}")
```

**User Experience**:
```
Scanning /home/user/projects...
⚠️  Skipped (no permission): /home/user/projects/restricted
✓ Found 5 repositories
```

### 4.4 Dirty Repository

**Handling**: Warn and provide options

```python
if repo.is_dirty:
    console.print(f"[yellow]⚠️  {repo.name} has uncommitted changes[/yellow]")
    
    if config.skip_dirty:
        console.print(f"[dim]   Skipped[/dim]")
        continue
    
    if config.interactive:
        choice = prompt("Pull anyway? [y/N/a=all]")
        if choice.lower() == 'n':
            continue
        elif choice.lower() == 'a':
            config.skip_dirty = False
```

**User Experience**:
```
⚠️  my-project has uncommitted changes
   - 2 modified files
   - 1 untracked file
💡 Use --skip-dirty to skip repos with changes
```

### 4.5 Authentication Failure

**Handling**: Detect and provide guidance

```python
if "Authentication failed" in stderr or "Permission denied" in stderr:
    return PullResult(
        repo=repo,
        success=False,
        error="Authentication failed",
        message=(
            "Cannot authenticate with remote.\n"
            "Check your SSH keys or credentials:\n"
            "  ssh -T git@github.com\n"
            "  git credential-cache exit"
        )
    )
```

**User Experience**:
```
❌ my-project: Authentication failed

💡 Check your SSH keys or credentials:
  Test SSH: ssh -T git@github.com
  Clear credentials: git credential-cache exit
  Setup SSH: https://docs.github.com/ssh
```

### 4.6 Network Error

**Handling**: Detect and suggest retry

```python
if "Could not resolve host" in stderr or "Network is unreachable" in stderr:
    return PullResult(
        repo=repo,
        success=False,
        error="Network error",
        message=(
            "Cannot reach remote server.\n"
            "Check your internet connection and try again."
        )
    )
```

**User Experience**:
```
❌ my-project: Network error
   Cannot reach github.com

💡 Check your internet connection and try again
```

### 4.7 Merge Conflicts

**Handling**: Detect and stop pull for that repo

```python
if "CONFLICT" in stdout or "Automatic merge failed" in stdout:
    return PullResult(
        repo=repo,
        success=False,
        error="Merge conflict",
        message=(
            "Merge conflicts detected.\n"
            "Please resolve manually:\n"
            f"  cd {repo.path}\n"
            "  git status\n"
            "  # resolve conflicts\n"
            "  git commit"
        )
    )
```

**User Experience**:
```
❌ my-project: Merge conflict detected

💡 Please resolve manually:
  cd /home/user/projects/my-project
  git status
  # resolve conflicts
  git add <files>
  git commit
```

### 4.8 Timeout

**Handling**: Allow user to configure timeout

```python
try:
    result = subprocess.run(
        ["git", "pull", "--all"],
        timeout=config.timeout,
        # ...
    )
except subprocess.TimeoutExpired:
    return PullResult(
        repo=repo,
        success=False,
        error="Timeout",
        message=(
            f"Operation timed out after {config.timeout}s.\n"
            "For large repos, increase timeout with --timeout"
        )
    )
```

**User Experience**:
```
❌ large-repo: Operation timed out after 300s

💡 For large repos, increase timeout:
  gittyup --timeout 600
```

## 5. Error Messages Best Practices

### 5.1 Message Structure

Every error message should include:
1. **What happened**: Clear statement of the error
2. **Where it happened**: Repository/file/path context
3. **Why it happened**: Root cause if known
4. **How to fix**: Actionable suggestions

### 5.2 Examples

**Bad**:
```
Error: Failed
```

**Good**:
```
❌ my-project: Pull failed

Details: Remote branch has been force-pushed
Location: /home/user/projects/my-project

💡 Solution:
  cd /home/user/projects/my-project
  git fetch --all
  git reset --hard origin/main
```

### 5.3 Error Message Templates

```python
ERROR_TEMPLATES = {
    "git_not_found": {
        "title": "Git is not installed",
        "details": "The 'git' command was not found in your PATH",
        "solution": [
            "Install git for your platform:",
            "  Ubuntu/Debian: sudo apt install git",
            "  macOS: brew install git",
            "  Windows: https://git-scm.com/download/win"
        ]
    },
    "auth_failed": {
        "title": "Authentication failed",
        "details": "Could not authenticate with remote server",
        "solution": [
            "Check your credentials:",
            "  SSH: ssh -T git@github.com",
            "  HTTPS: git credential-cache exit",
            "  Setup: https://docs.github.com/authentication"
        ]
    },
    # ... more templates
}
```

## 6. Logging Strategy

### 6.1 Log Levels

- **DEBUG**: Detailed information for diagnosis
- **INFO**: General information about operations
- **WARNING**: Something unexpected but not fatal
- **ERROR**: Error that prevented an operation
- **CRITICAL**: Application-level failure

### 6.2 What to Log

**Always Log**:
- Application start/stop
- Configuration loaded
- Number of repositories found
- Each pull operation (success/failure)
- All exceptions

**Never Log**:
- Credentials or tokens
- SSH keys
- Personal access tokens
- Sensitive file contents

### 6.3 Log Format

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    handlers=[
        logging.FileHandler('gittyup.log'),
        logging.StreamHandler()
    ]
)
```

**Example Log Output**:
```
2025-10-26 10:30:00 | INFO     | gittyup.main | Starting Gitty Up v1.0.0
2025-10-26 10:30:00 | INFO     | gittyup.config | Loaded config from .gittyup.yml
2025-10-26 10:30:01 | INFO     | gittyup.scanner | Scanning /home/user/projects
2025-10-26 10:30:02 | INFO     | gittyup.scanner | Found 15 repositories
2025-10-26 10:30:03 | INFO     | gittyup.git | Pulling my-project: success
2025-10-26 10:30:05 | WARNING  | gittyup.git | Pulling other-project: skipped (dirty)
2025-10-26 10:30:07 | ERROR    | gittyup.git | Pulling broken-project: auth failed
2025-10-26 10:30:10 | INFO     | gittyup.main | Complete: 13 success, 1 skip, 1 fail
```

## 7. User Feedback During Operations

### 7.1 Progress Indication

```python
with Progress() as progress:
    task = progress.add_task(
        "Pulling repositories...",
        total=len(repositories)
    )
    
    for repo in repositories:
        result = pull_repository(repo)
        progress.update(task, advance=1)
```

**User Experience**:
```
Pulling repositories... ━━━━━━━━━━━━━━━━━━━━ 15/15 100%
```

### 7.2 Real-time Updates

```python
console.print(f"[cyan]→[/cyan] Pulling {repo.name}...", end="")
result = pull_repository(repo)
if result.success:
    console.print(" [green]✓[/green]")
else:
    console.print(" [red]✗[/red]")
```

**User Experience**:
```
→ Pulling my-project... ✓
→ Pulling other-project... ✓
→ Pulling broken-project... ✗
```

## 8. Testing Error Handling

### 8.1 Unit Tests

```python
def test_handle_permission_error():
    """Test that permission errors are handled gracefully"""
    scanner = RepositoryScanner()
    with mock.patch('pathlib.Path.iterdir') as mock_iter:
        mock_iter.side_effect = PermissionError("Access denied")
        result = scanner.scan(Path("/test"))
        assert len(result.errors) == 1
        assert "Permission denied" in result.errors[0]

def test_handle_git_pull_timeout():
    """Test that git pull timeouts are handled"""
    git_ops = GitOperations(timeout=1)
    with mock.patch('subprocess.run') as mock_run:
        mock_run.side_effect = subprocess.TimeoutExpired("git", 1)
        result = git_ops.pull(repo)
        assert not result.success
        assert "timeout" in result.error.lower()
```

### 8.2 Integration Tests

```python
def test_error_recovery_workflow():
    """Test that one failure doesn't stop other operations"""
    # Setup: 3 repos, middle one will fail
    repos = setup_test_repos(3)
    make_repo_fail(repos[1])
    
    # Execute
    results = orchestrator.pull_all(repos)
    
    # Verify
    assert results[0].success
    assert not results[1].success
    assert results[2].success
```

## 9. Error Recovery Mechanisms

### 9.1 Retry Logic

```python
def pull_with_retry(repo: Repository, max_retries: int = 3) -> PullResult:
    """Retry git pull on transient errors"""
    for attempt in range(max_retries):
        result = pull_repository(repo)
        
        if result.success:
            return result
        
        if is_transient_error(result.error):
            logger.info(f"Retry {attempt + 1}/{max_retries} for {repo.name}")
            time.sleep(2 ** attempt)  # Exponential backoff
        else:
            break  # Don't retry on permanent errors
    
    return result

def is_transient_error(error: str) -> bool:
    """Check if error is transient and worth retrying"""
    transient_patterns = [
        "Connection reset",
        "Temporary failure",
        "timeout",
        "503 Service Unavailable"
    ]
    return any(pattern in error for pattern in transient_patterns)
```

### 9.2 Graceful Degradation

```python
# If git pull fails, try git fetch
if not pull_result.success:
    logger.info(f"Pull failed for {repo.name}, trying fetch...")
    fetch_result = fetch_repository(repo)
    if fetch_result.success:
        return PullResult(
            repo=repo,
            success=True,
            message="Fetched (pull failed, but fetch succeeded)",
            partial=True
        )
```

## 10. Documentation

Every error should be documented:

1. **Error Reference**: List all possible errors
2. **Troubleshooting Guide**: Common problems and solutions
3. **FAQ**: Frequently asked questions about errors
4. **Examples**: Real-world error scenarios and fixes

Include in `docs/errors.md` and accessible via `gittyup help errors`

