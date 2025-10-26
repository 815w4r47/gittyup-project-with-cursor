"""
Gitty Up - Synchronize all your git repositories with one command.

A professional-grade CLI tool for developers who work across multiple
git repositories and want to ensure they're all up-to-date.
"""

__version__ = "0.1.0"
__author__ = "Gitty Up Contributors"
__license__ = "MIT"

from gittyup.cli.commands import cli

__all__ = ["cli", "__version__"]

