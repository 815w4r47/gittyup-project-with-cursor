# Contributing to Gitty Up

Thank you for your interest in contributing to Gitty Up! 🎉

## Getting Started

### Development Setup

1. Fork the repository on GitHub
2. Clone your fork locally:
   ```bash
   git clone https://github.com/yourusername/gittyup.git
   cd gittyup
   ```

3. Set up the development environment:
   ```bash
   # Create virtual environment
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Install dependencies
   pip install -r requirements-dev.txt
   
   # Install package in editable mode
   pip install -e .
   
   # Set up pre-commit hooks
   pre-commit install
   ```

4. Create a branch for your changes:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Workflow

### Code Style

We use the following tools to maintain code quality:
- **black**: Code formatting (line length: 88)
- **mypy**: Type checking
- **flake8**: Linting
- **pytest**: Testing

These are automatically run by pre-commit hooks on each commit.

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov

# Run specific test file
pytest tests/unit/test_scanner.py

# Run specific test
pytest tests/unit/test_scanner.py::test_is_git_repo

# Run with verbosity
pytest -v

# Run in parallel
pytest -n auto
```

### Type Checking

```bash
# Check types
mypy src/gittyup

# Check specific file
mypy src/gittyup/core/scanner.py
```

### Code Formatting

```bash
# Format all code
black .

# Check formatting without changing
black --check .
```

## Making Changes

### Before You Start

1. Check the [issues](https://github.com/yourusername/gittyup/issues) to see if someone is already working on it
2. For major changes, open an issue first to discuss your idea
3. Review the [plans/](plans/) directory for architectural guidance

### Writing Code

1. **Follow the existing code structure**
   - See [plans/03_technical_design.md](plans/03_technical_design.md) for architecture
   - Keep modules focused and single-purpose
   - Use type hints on all functions

2. **Write tests**
   - Unit tests for new functions
   - Integration tests for workflows
   - Aim for >85% coverage
   - See [plans/06_testing_strategy.md](plans/06_testing_strategy.md)

3. **Document your code**
   - Docstrings for all public functions/classes
   - Update README if adding user-facing features
   - Update CHANGELOG.md

4. **Handle errors gracefully**
   - Use custom exceptions from `gittyup.exceptions`
   - Provide helpful error messages
   - See [plans/04_error_handling_strategy.md](plans/04_error_handling_strategy.md)

### Commit Messages

Follow conventional commits format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Examples:
```
feat(scanner): add depth limit option

Implement max_depth parameter to limit directory traversal depth.
This improves performance for large directory trees.

Closes #42
```

```
fix(git-ops): handle timeout errors gracefully

Previously, timeout errors would crash the application.
Now they are caught and reported as failed operations.
```

## Pull Request Process

1. **Update your branch** with the latest main:
   ```bash
   git fetch origin
   git rebase origin/main
   ```

2. **Ensure all checks pass**:
   - All tests pass
   - Code coverage ≥85%
   - No type errors
   - Code is formatted
   - Pre-commit hooks pass

3. **Update documentation**:
   - README.md if adding features
   - CHANGELOG.md with your changes
   - Docstrings and comments

4. **Create the pull request**:
   - Use a clear, descriptive title
   - Reference any related issues
   - Describe what changes you made and why
   - Add screenshots if applicable

5. **Respond to feedback**:
   - Address review comments
   - Push additional commits if needed
   - Be respectful and collaborative

## Code Review

All contributions require code review before merging. Reviewers will check:
- Code quality and style
- Test coverage
- Documentation
- Performance implications
- Compatibility

## Testing Across Platforms

If possible, test your changes on:
- Linux
- macOS
- Windows

We have CI/CD that will test on all platforms, but local testing helps catch issues early.

## Reporting Bugs

### Before Reporting

1. Search existing issues to avoid duplicates
2. Update to the latest version
3. Verify the bug is reproducible

### Bug Report Template

```markdown
**Description**
A clear description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Run command '...'
2. See error

**Expected Behavior**
What you expected to happen.

**Actual Behavior**
What actually happened.

**Environment**
- OS: [e.g., Ubuntu 22.04, macOS 14, Windows 11]
- Python version: [e.g., 3.10.5]
- Gitty Up version: [e.g., 0.1.0]

**Additional Context**
Any other relevant information.
```

## Feature Requests

We welcome feature requests! Please:
1. Check if it's already requested
2. Describe the problem it solves
3. Explain your proposed solution
4. Consider submitting a PR yourself!

## Questions?

- Open a [Discussion](https://github.com/yourusername/gittyup/discussions)
- Join our community chat (coming soon)
- Check the [documentation](https://github.com/yourusername/gittyup#readme)

## Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive experience for everyone.

### Expected Behavior

- Be respectful and considerate
- Welcome newcomers warmly
- Give constructive feedback
- Focus on what's best for the community
- Show empathy towards others

### Unacceptable Behavior

- Harassment or discrimination
- Trolling or insulting comments
- Personal or political attacks
- Publishing others' private information
- Any conduct that would be inappropriate in a professional setting

### Enforcement

Violations of the code of conduct may be reported to the project maintainers. All complaints will be reviewed and investigated promptly and fairly.

## Recognition

Contributors will be recognized in:
- README.md contributors section
- GitHub contributors page
- Release notes for significant contributions

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Gitty Up! Your efforts help make this tool better for everyone. 🚀

