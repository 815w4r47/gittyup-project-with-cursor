# Gitty Up 🚀

**Synchronize all your git repositories with one command**

A professional-grade CLI tool for developers who work across multiple git repositories and want to ensure they're all up-to-date before starting work.

## The Problem

When working on multiple computers or with many team members, and across many projects, it's easy to start working on an existing one and forget to do a `git pull`. Then when it's time to commit the changes, you realize you have merge conflicts and more. This is not fun.

## The Solution

Run `gittyup` in your projects folder and it will:
- 🔍 Recursively scan for all git repositories
- ⬇️ Execute `git pull --all` on each repository
- ✅ Show clear, color-coded status for each operation
- ⚠️ Detect and warn about uncommitted changes
- 📊 Provide a summary of all operations
- 🛡️ Handle errors gracefully without crashing

## Quick Start

### Installation

```bash
# From PyPI (coming soon)
pip install gittyup

# Or install from source
pip install -e .
```

### Basic Usage

```bash
# Update all repos in current directory
gittyup

# Update repos in specific directory
gittyup /path/to/projects

# Dry run (see what would happen)
gittyup --dry-run

# Skip repos with uncommitted changes
gittyup --skip-dirty
```

## Features

### Core Features (MVP - v0.1)
- ✅ Recursive git repository discovery
- ✅ Execute `git pull --all` on all repos
- ✅ Detect uncommitted changes
- ✅ Color-coded output
- ✅ Summary statistics
- ✅ Basic CLI options

### Coming Soon
- ⏳ YAML configuration file support
- ⏳ Pattern-based filtering
- ⏳ Multiple verbosity levels
- ⏳ JSON output for scripting
- ⏳ Parallel processing
- ⏳ Progress indicators

## Command Line Options

```
Options:
  --depth N           Maximum depth to scan (default: unlimited)
  --dry-run           Show what would happen without doing it
  --skip-dirty        Skip repositories with uncommitted changes
  --timeout N         Timeout for each git pull in seconds
  --verbose, -v       Increase output verbosity
  --quiet, -q         Decrease output verbosity
  --no-color          Disable colored output
  --version           Show version number
  --help              Show help message
```

## Development Status

🚧 **Current Status**: Alpha / In Development

This project is actively under development. The MVP is being built following a comprehensive plan. See the [plans/](plans/) directory for detailed documentation.

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Development Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/gittyup.git
cd gittyup

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Run tests
pytest

# Run with coverage
pytest --cov

# Format code
black .

# Type checking
mypy src/gittyup
```

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Credits

Created by developers who got tired of forgetting to pull before starting work! 😅

## Support

- 📫 Issues: [GitHub Issues](https://github.com/yourusername/gittyup/issues)
- 📖 Documentation: [GitHub Wiki](https://github.com/yourusername/gittyup/wiki)

---

**Let's Gitty Up and go! 🎉**

