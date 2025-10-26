"""
Custom exceptions for Gitty Up.

Defines the exception hierarchy for application-specific errors.
"""


class GittyUpError(Exception):
    """Base exception for all Gitty Up errors."""

    def __init__(self, message: str, suggestion: str = "") -> None:
        """
        Initialize the exception.

        Args:
            message: Error message
            suggestion: Optional suggestion for how to fix the error
        """
        self.message = message
        self.suggestion = suggestion
        super().__init__(self.message)


class ConfigError(GittyUpError):
    """Configuration-related errors."""

    pass


class InvalidConfigError(ConfigError):
    """Invalid configuration file or settings."""

    pass


class ConfigFileNotFoundError(ConfigError):
    """Configuration file not found."""

    pass


class ConfigValidationError(ConfigError):
    """Configuration validation failed."""

    pass


class ScanError(GittyUpError):
    """Directory scanning errors."""

    pass


class InvalidPathError(ScanError):
    """Invalid file or directory path."""

    pass


class DepthLimitExceededError(ScanError):
    """Maximum directory depth exceeded."""

    pass


class GitOperationError(GittyUpError):
    """Git operation errors."""

    pass


class GitNotFoundError(GitOperationError):
    """Git executable not found."""

    pass


class NotAGitRepoError(GitOperationError):
    """Directory is not a git repository."""

    pass


class PullFailedError(GitOperationError):
    """Git pull operation failed."""

    pass


class TimeoutError(GitOperationError):
    """Git operation timed out."""

    pass


class AuthenticationError(GitOperationError):
    """Git authentication failed."""

    pass


class NetworkError(GitOperationError):
    """Network error during git operation."""

    pass


class DirtyRepoError(GitOperationError):
    """Repository has uncommitted changes."""

    pass


class MergeConflictError(GitOperationError):
    """Merge conflict detected."""

    pass


class ValidationError(GittyUpError):
    """Input validation errors."""

    pass


class InvalidPatternError(ValidationError):
    """Invalid pattern in configuration."""

    pass

