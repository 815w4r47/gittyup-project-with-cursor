"""
Configuration schema definitions for Gitty Up.
"""

from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator, model_validator


class ColorConfig(BaseModel):
    """Color configuration for output."""
    success: str = Field(default="green", description="Color for success messages")
    warning: str = Field(default="yellow", description="Color for warning messages")
    error: str = Field(default="red", description="Color for error messages")
    info: str = Field(default="cyan", description="Color for info messages")
    repository: str = Field(default="bold", description="Color for repository names")
    
    @field_validator('*')
    @classmethod
    def validate_colors(cls, v):
        """Validate color values."""
        valid_colors = {
            'black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
            'bright_black', 'bright_red', 'bright_green', 'bright_yellow',
            'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white',
            'bold', 'dim', 'italic', 'underline', 'strikethrough'
        }
        if v not in valid_colors:
            raise ValueError(f"Invalid color '{v}'. Valid colors: {', '.join(sorted(valid_colors))}")
        return v


class FilterConfig(BaseModel):
    """Filtering configuration."""
    include_patterns: List[str] = Field(default_factory=list, description="Include repositories matching these patterns")
    exclude_patterns: List[str] = Field(default_factory=list, description="Exclude repositories matching these patterns")
    only_outdated: bool = Field(default=False, description="Only process repositories that need updates")
    follow_symlinks: bool = Field(default=False, description="Follow symbolic links during scanning")
    
    @field_validator('include_patterns', 'exclude_patterns')
    @classmethod
    def validate_patterns(cls, v):
        """Validate pattern syntax."""
        # Basic validation - could be enhanced with regex compilation
        for pattern in v:
            if not isinstance(pattern, str) or not pattern.strip():
                raise ValueError("Patterns must be non-empty strings")
        return v


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = Field(default="INFO", description="Logging level")
    file: Optional[Path] = Field(default=None, description="Log file path")
    format: str = Field(default="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s", 
                       description="Log format string")
    max_size: int = Field(default=10 * 1024 * 1024, description="Maximum log file size in bytes")
    backup_count: int = Field(default=5, description="Number of backup log files to keep")
    
    @field_validator('level')
    @classmethod
    def validate_level(cls, v):
        """Validate logging level."""
        valid_levels = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid logging level '{v}'. Valid levels: {', '.join(valid_levels)}")
        return v.upper()


class GitConfig(BaseModel):
    """Git-specific configuration."""
    timeout: int = Field(default=300, description="Timeout for git operations in seconds")
    skip_dirty: bool = Field(default=False, description="Skip repositories with uncommitted changes")
    parallel: int = Field(default=1, description="Number of parallel git operations")
    retry_count: int = Field(default=3, description="Number of retries for failed operations")
    retry_delay: float = Field(default=1.0, description="Delay between retries in seconds")
    
    @field_validator('timeout', 'parallel', 'retry_count')
    @classmethod
    def validate_positive_int(cls, v):
        """Validate positive integers."""
        if v <= 0:
            raise ValueError("Value must be positive")
        return v
    
    @field_validator('retry_delay')
    @classmethod
    def validate_positive_float(cls, v):
        """Validate positive floats."""
        if v <= 0:
            raise ValueError("Value must be positive")
        return v


class OutputConfig(BaseModel):
    """Output configuration."""
    verbose: int = Field(default=0, description="Verbosity level (0-3)")
    quiet: bool = Field(default=False, description="Quiet mode (minimal output)")
    no_color: bool = Field(default=False, description="Disable colored output")
    json_output: bool = Field(default=False, description="Output results as JSON")
    show_progress: bool = Field(default=True, description="Show progress bars")
    show_summary: bool = Field(default=True, description="Show summary panel")
    
    @field_validator('verbose')
    @classmethod
    def validate_verbose(cls, v):
        """Validate verbosity level."""
        if not 0 <= v <= 3:
            raise ValueError("Verbosity level must be between 0 and 3")
        return v


class Config(BaseModel):
    """Main configuration model for Gitty Up."""
    
    # Core settings
    depth: Optional[int] = Field(default=None, description="Maximum depth to scan")
    dry_run: bool = Field(default=False, description="Show what would happen without doing it")
    
    # Sub-configurations
    colors: ColorConfig = Field(default_factory=ColorConfig, description="Color configuration")
    filters: FilterConfig = Field(default_factory=FilterConfig, description="Filtering configuration")
    logging: LoggingConfig = Field(default_factory=LoggingConfig, description="Logging configuration")
    git: GitConfig = Field(default_factory=GitConfig, description="Git configuration")
    output: OutputConfig = Field(default_factory=OutputConfig, description="Output configuration")
    
    # Path settings
    target_path: Optional[Path] = Field(default=None, description="Target path to scan")
    
    @field_validator('depth')
    @classmethod
    def validate_depth(cls, v):
        """Validate depth value."""
        if v is not None and v <= 0:
            raise ValueError("Depth must be positive")
        return v
    
    @model_validator(mode='after')
    def validate_quiet_verbose(self):
        """Validate that quiet and verbose are not both set."""
        if self.output.quiet and self.output.verbose > 0:
            raise ValueError("Cannot set both quiet and verbose modes")
        return self
    
    @model_validator(mode='after')
    def validate_json_output(self):
        """Validate JSON output settings."""
        if self.output.json_output and self.output.verbose > 0:
            # JSON output should be quiet
            self.output.verbose = 0
            self.output.quiet = True
        return self
    
    model_config = {
        "validate_assignment": True,
        "extra": "forbid",
        "use_enum_values": True,
    }


class ConfigFile(BaseModel):
    """Configuration file model."""
    config: Config = Field(default_factory=Config, description="Main configuration")
    version: str = Field(default="1.0", description="Configuration file version")
    
    model_config = {
        "validate_assignment": True,
        "extra": "forbid",
    }


# Default configuration
DEFAULT_CONFIG = Config()

# Configuration file names to search for
CONFIG_FILE_NAMES = [
    ".gittyup.yml",
    ".gittyup.yaml", 
    "gittyup.yml",
    "gittyup.yaml",
    ".gittyup.json",
    "gittyup.json"
]

# Configuration search paths (in order of precedence)
CONFIG_SEARCH_PATHS = [
    Path.cwd(),  # Current directory
    Path.home() / ".config" / "gittyup",  # XDG config directory
    Path.home(),  # Home directory
    Path("/etc/gittyup"),  # System-wide config
]
