# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project structure
- Development environment setup
- Project planning documentation
- Basic package configuration

## [0.1.0] - TBD

### Added
- Recursive git repository scanning
- `git pull --all` execution on discovered repositories
- Color-coded terminal output
- Status detection for uncommitted changes
- Basic CLI interface with Click
- Summary statistics after operations
- Error handling for common scenarios
- Documentation and README

### Features
- `gittyup` command to update all repos in current directory
- `gittyup <path>` to update repos in specific directory
- `--dry-run` flag to preview operations
- `--skip-dirty` flag to skip repos with uncommitted changes
- `--depth` option to limit directory traversal depth
- `--verbose` and `--quiet` options for output control

[Unreleased]: https://github.com/yourusername/gittyup/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yourusername/gittyup/releases/tag/v0.1.0

