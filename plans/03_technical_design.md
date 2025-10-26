# Technical Design Document

## 1. System Architecture

### 1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     CLI Interface                        │
│  (Click framework, argument parsing, command routing)   │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                 Core Orchestrator                        │
│     (Coordinates scanning, validation, execution)        │
└─────┬──────────────┬──────────────┬────────────────────┘
      │              │               │
┌─────▼──────┐ ┌────▼─────┐  ┌─────▼──────────┐
│  Scanner   │ │Git Ops   │  │ Config Manager │
│  Module    │ │  Module  │  │                │
└────────────┘ └──────────┘  └────────────────┘
      │              │               │
┌─────▼──────────────▼───────────────▼────────────────────┐
│              Output & Reporting Layer                    │
│     (Rich console, progress bars, formatting)            │
└──────────────────────────────────────────────────────────┘
```

### 1.2 Module Breakdown

#### CLI Module (`cli/`)
- **Purpose**: Handle all user interaction
- **Responsibilities**:
  - Parse command-line arguments
  - Validate user input
  - Route commands to appropriate handlers
  - Format and display output
- **Key Classes**:
  - `GittyUpCLI`: Main CLI application class
  - `OutputFormatter`: Handle colored output
  - `ProgressDisplay`: Manage progress indicators

#### Core Module (`core/`)
- **Purpose**: Implement business logic
- **Responsibilities**:
  - Directory scanning and traversal
  - Git repository identification
  - Git operations execution
  - Result aggregation
- **Key Classes**:
  - `RepositoryScanner`: Find git repositories
  - `GitOperations`: Execute git commands
  - `RepositoryManager`: Manage repository state
  - `Orchestrator`: Coordinate operations

#### Config Module (`config/`)
- **Purpose**: Manage configuration
- **Responsibilities**:
  - Load configuration from files
  - Merge CLI and file configs
  - Validate configuration
  - Provide defaults
- **Key Classes**:
  - `Config`: Configuration container
  - `ConfigLoader`: Load from various sources
  - `ConfigValidator`: Validate configuration

#### Models Module (`models/`)
- **Purpose**: Define data structures
- **Responsibilities**:
  - Repository representation
  - Operation results
  - Configuration schema
- **Key Classes**:
  - `Repository`: Git repository model
  - `ScanResult`: Scan operation result
  - `PullResult`: Pull operation result
  - `Summary`: Overall execution summary

#### Utils Module (`utils/`)
- **Purpose**: Provide utility functions
- **Responsibilities**:
  - Logging setup
  - Path manipulation
  - Validation helpers
  - Common utilities
- **Key Functions**:
  - `setup_logging()`: Configure logging
  - `is_git_repo()`: Check if directory is git repo
  - `format_time()`: Format time durations
  - `validate_path()`: Validate file paths

#### Exceptions Module (`exceptions/`)
- **Purpose**: Define custom exceptions
- **Responsibilities**:
  - Application-specific errors
  - Error hierarchy
  - Error messages
- **Key Classes**:
  - `GittyUpError`: Base exception
  - `ConfigError`: Configuration errors
  - `GitOperationError`: Git operation failures
  - `ScanError`: Scanning errors

## 2. Data Models

### 2.1 Repository Model

```python
@dataclass
class Repository:
    """Represents a git repository"""
    path: Path
    name: str
    is_dirty: bool
    current_branch: str
    remotes: List[str]
    has_untracked: bool
    has_uncommitted: bool
    last_commit_date: Optional[datetime]
    
    def __str__(self) -> str:
        return f"{self.name} ({self.path})"
```

### 2.2 Operation Result Models

```python
@dataclass
class PullResult:
    """Result of a git pull operation"""
    repository: Repository
    success: bool
    message: str
    output: str
    error: Optional[str]
    duration: float
    updated: bool  # True if changes were pulled
    
    @property
    def status(self) -> str:
        if self.success:
            return "updated" if self.updated else "up-to-date"
        return "failed"

@dataclass
class ScanResult:
    """Result of directory scan"""
    repositories: List[Repository]
    scan_duration: float
    total_directories_scanned: int
    errors: List[str]

@dataclass  
class Summary:
    """Overall execution summary"""
    total_repos: int
    successful: int
    failed: int
    skipped: int
    up_to_date: int
    duration: float
    failed_repos: List[str]
    
    def success_rate(self) -> float:
        if self.total_repos == 0:
            return 0.0
        return (self.successful / self.total_repos) * 100
```

### 2.3 Configuration Model

```python
@dataclass
class Config:
    """Application configuration"""
    # Paths
    target_path: Path = Path.cwd()
    
    # Scanning options
    max_depth: Optional[int] = None
    follow_symlinks: bool = False
    
    # Operation options
    skip_dirty: bool = False
    dry_run: bool = False
    timeout: int = 300  # seconds
    parallel: bool = False
    max_parallel: int = 4
    
    # Output options
    verbose: int = 1  # 0=quiet, 1=normal, 2=verbose, 3=debug
    use_color: bool = True
    json_output: bool = False
    
    # Filtering
    include_patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    
    # Logging
    log_file: Optional[Path] = None
    log_level: str = "INFO"
```

## 3. Core Algorithms

### 3.1 Repository Scanner

```
Algorithm: scan_for_repositories(root_path, config)
Input: root_path (Path), config (Config)
Output: List[Repository]

1. Initialize empty repository list
2. Initialize queue with root_path at depth 0
3. While queue is not empty:
   a. Dequeue (current_path, depth)
   b. If depth > max_depth: continue
   c. If current_path matches exclude pattern: continue
   d. If current_path/.git exists:
      - Create Repository object
      - Gather repository metadata
      - Add to repository list
      - Don't descend further (skip subdirs)
   e. Else:
      - List subdirectories
      - Enqueue subdirectories with depth+1
4. Apply include/exclude filters
5. Return sorted repository list
```

### 3.2 Git Pull Executor

```
Algorithm: execute_pull(repository, config)
Input: repository (Repository), config (Config)
Output: PullResult

1. Start timer
2. If config.dry_run:
   - Return simulated result
3. Change to repository.path
4. If config.skip_dirty and repository.is_dirty:
   - Return skipped result
5. Try:
   a. Execute 'git pull --all'
   b. Capture stdout and stderr
   c. Parse output to determine if updated
   d. Create success result
6. Catch timeout:
   - Create timeout error result
7. Catch git error:
   - Create failure result with error message
8. Stop timer
9. Return result with duration
```

### 3.3 Status Checker

```
Algorithm: check_repository_status(path)
Input: path (Path)
Output: Repository

1. Change to path
2. Get repository name from path
3. Check for uncommitted changes:
   - Run 'git diff --quiet'
   - Set has_uncommitted based on exit code
4. Check for untracked files:
   - Run 'git ls-files --others --exclude-standard'
   - Set has_untracked if output non-empty
5. Get current branch:
   - Run 'git branch --show-current'
6. Get remotes:
   - Run 'git remote'
   - Parse into list
7. Get last commit date:
   - Run 'git log -1 --format=%ci'
8. Set is_dirty = has_uncommitted OR has_untracked
9. Create and return Repository object
```

## 4. Technology Choices and Rationale

### 4.1 Core Dependencies

#### Click (CLI Framework)
**Why**: 
- Industry standard for Python CLI apps
- Excellent documentation
- Automatic help generation
- Support for nested commands
- Color support built-in

**Alternatives Considered**:
- `argparse`: Too low-level, more boilerplate
- `typer`: Good but less mature ecosystem

#### Rich (Terminal Output)
**Why**:
- Beautiful, modern terminal output
- Progress bars, tables, syntax highlighting
- Excellent cross-platform support
- Active development
- Handles NO_COLOR automatically

**Alternatives Considered**:
- `colorama`: Basic, less features
- `termcolor`: Limited functionality

#### GitPython (Git Operations)
**Why**:
- Comprehensive git functionality
- Pythonic API
- Well maintained
- Good error handling
- Widely used in production

**Alternatives Considered**:
- `subprocess` + git commands: More brittle, harder to test
- `pygit2`: More complex, C dependencies

#### Pydantic (Data Validation)
**Why**:
- Powerful data validation
- Great for configuration
- Type safety
- Clear error messages
- Excellent performance

**Alternatives Considered**:
- `dataclasses`: No validation
- `attrs`: Less validation features

### 4.2 Development Tools

#### pytest (Testing)
- Standard Python testing framework
- Rich plugin ecosystem
- Great fixtures system
- Parallel test execution

#### black (Code Formatting)
- Opinionated formatter
- Zero configuration
- Industry standard
- Saves time on style debates

#### mypy (Type Checking)
- Static type checking
- Catches bugs early
- Improves IDE support
- Documentation through types

#### pre-commit (Git Hooks)
- Automate quality checks
- Run linters before commit
- Consistent across team
- Easy to configure

## 5. File Structure

```
gittyup/
├── .gitignore
├── .pre-commit-config.yaml
├── pyproject.toml
├── setup.py
├── README.md
├── LICENSE
├── CHANGELOG.md
├── requirements.txt
├── requirements-dev.txt
├── docs/
│   ├── installation.md
│   ├── usage.md
│   ├── configuration.md
│   └── api/
│       └── (auto-generated API docs)
├── src/
│   └── gittyup/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── commands.py
│       │   ├── options.py
│       │   └── output.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── scanner.py
│       │   ├── git_ops.py
│       │   ├── repo_manager.py
│       │   └── orchestrator.py
│       ├── config/
│       │   ├── __init__.py
│       │   ├── settings.py
│       │   ├── defaults.py
│       │   └── loader.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── repository.py
│       │   ├── results.py
│       │   └── config.py
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── logger.py
│       │   ├── validators.py
│       │   └── helpers.py
│       └── exceptions/
│           ├── __init__.py
│           └── errors.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_scanner.py
│   │   ├── test_git_ops.py
│   │   ├── test_config.py
│   │   └── test_models.py
│   ├── integration/
│   │   ├── test_cli.py
│   │   ├── test_full_workflow.py
│   │   └── test_error_scenarios.py
│   └── fixtures/
│       └── test_repos/
│           └── (test git repositories)
└── examples/
    ├── basic_usage.sh
    ├── advanced_config.yml
    └── custom_workflow.sh
```

## 6. External Interfaces

### 6.1 Command Line Interface

```bash
# Basic usage
gittyup

# Specify path
gittyup /path/to/projects

# With options
gittyup --depth 3 --skip-dirty --verbose

# Dry run
gittyup --dry-run

# JSON output for scripting
gittyup --json > results.json
```

### 6.2 Configuration File Interface

```yaml
# .gittyup.yml
depth: 5
skip_dirty: true
timeout: 300
verbose: true

exclude_patterns:
  - "**/node_modules/**"
  - "**/.venv/**"
  - "**/vendor/**"

include_patterns:
  - "**/.git"

logging:
  level: INFO
  file: ~/.gittyup/gittyup.log
```

### 6.3 Programmatic API

```python
# For advanced users who want to use gittyup as a library
from gittyup import GittyUp

# Create instance
gu = GittyUp(path="/path/to/projects", skip_dirty=True)

# Scan for repositories
repos = gu.scan()

# Pull all
results = gu.pull_all(repos)

# Get summary
summary = gu.get_summary(results)
```

## 7. Performance Considerations

### 7.1 Optimization Strategies

1. **Lazy Loading**: Don't load full git info until needed
2. **Caching**: Cache repository list between runs
3. **Parallel Processing**: Process multiple repos simultaneously
4. **Early Termination**: Skip subdirectories once git repo found
5. **Efficient Filtering**: Apply filters early in scan
6. **Progress Streaming**: Show results as they complete

### 7.2 Performance Targets

| Metric | Target |
|--------|--------|
| Scan 1000 directories | < 5 seconds |
| Process 50 repositories | < 60 seconds |
| Memory usage | < 100MB |
| CPU usage (idle scanning) | < 25% |
| Time to first result | < 1 second |

### 7.3 Scalability Limits

- Max directory depth: 20 levels
- Max repositories: 1000 (without parallelism)
- Max repository size: No limit (uses git commands)
- Concurrent pulls: 4-8 (configurable)

## 8. Security Considerations

### 8.1 Threat Model

1. **Malicious Git Repositories**: User scans untrusted code
2. **Command Injection**: Malicious repo names or paths
3. **Credential Exposure**: Git credentials in logs
4. **Resource Exhaustion**: Scanning huge directory trees

### 8.2 Security Measures

1. **Input Validation**: Sanitize all file paths and patterns
2. **Safe Git Operations**: Use GitPython, not shell commands
3. **Credential Safety**: Never log credentials or tokens
4. **Resource Limits**: Implement timeouts and depth limits
5. **Safe Defaults**: Conservative defaults for destructive operations

## 9. Testing Strategy

### 9.1 Unit Tests
- Test each module in isolation
- Mock git operations
- Test error conditions
- Target: 90% code coverage

### 9.2 Integration Tests
- Test with real git repositories
- Test full workflows
- Test error scenarios
- Test on different OS platforms

### 9.3 Performance Tests
- Benchmark scanning speed
- Benchmark pull operations
- Test with large directory trees
- Memory profiling

### 9.4 User Acceptance Tests
- Manual testing of common workflows
- Beta user feedback
- Documentation walkthrough
- Edge case testing

## 10. Deployment Architecture

### 10.1 Installation Methods

1. **PyPI**: `pip install gittyup`
2. **pipx**: `pipx install gittyup` (recommended)
3. **Homebrew**: `brew install gittyup` (future)
4. **Docker**: `docker run gittyup` (future)

### 10.2 Version Management

- Semantic versioning (MAJOR.MINOR.PATCH)
- CHANGELOG.md for release notes
- GitHub releases with binaries
- PyPI for Python package distribution

### 10.3 Update Strategy

- Check for updates on execution (opt-in)
- Notify user of new versions
- Self-update command (future)
- Breaking change warnings

