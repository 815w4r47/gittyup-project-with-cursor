"""
Tests for configuration schema.
"""

import pytest
from pathlib import Path
from pydantic import ValidationError

from gittyup.config.schema import (
    Config,
    ColorConfig,
    FilterConfig,
    LoggingConfig,
    GitConfig,
    OutputConfig,
    ConfigFile,
    DEFAULT_CONFIG,
)


class TestColorConfig:
    """Test ColorConfig model."""
    
    def test_default_colors(self):
        """Test default color values."""
        colors = ColorConfig()
        assert colors.success == "green"
        assert colors.warning == "yellow"
        assert colors.error == "red"
        assert colors.info == "cyan"
        assert colors.repository == "bold"
    
    def test_valid_colors(self):
        """Test valid color values."""
        colors = ColorConfig(
            success="bright_green",
            warning="bright_yellow",
            error="bright_red",
            info="bright_cyan",
            repository="bold"
        )
        assert colors.success == "bright_green"
        assert colors.warning == "bright_yellow"
        assert colors.error == "bright_red"
        assert colors.info == "bright_cyan"
        assert colors.repository == "bold"
    
    def test_invalid_colors(self):
        """Test invalid color values."""
        with pytest.raises(ValidationError) as exc_info:
            ColorConfig(success="invalid_color")
        
        assert "Invalid color" in str(exc_info.value)


class TestFilterConfig:
    """Test FilterConfig model."""
    
    def test_default_filters(self):
        """Test default filter values."""
        filters = FilterConfig()
        assert filters.include_patterns == []
        assert filters.exclude_patterns == []
        assert filters.only_outdated is False
        assert filters.follow_symlinks is False
    
    def test_valid_patterns(self):
        """Test valid pattern values."""
        filters = FilterConfig(
            include_patterns=["**/project*", "**/src/**"],
            exclude_patterns=["**/node_modules/**", "**/.venv/**"],
            only_outdated=True,
            follow_symlinks=True
        )
        assert filters.include_patterns == ["**/project*", "**/src/**"]
        assert filters.exclude_patterns == ["**/node_modules/**", "**/.venv/**"]
        assert filters.only_outdated is True
        assert filters.follow_symlinks is True
    
    def test_invalid_patterns(self):
        """Test invalid pattern values."""
        with pytest.raises(ValidationError) as exc_info:
            FilterConfig(include_patterns=[""])
        
        assert "Patterns must be non-empty strings" in str(exc_info.value)


class TestLoggingConfig:
    """Test LoggingConfig model."""
    
    def test_default_logging(self):
        """Test default logging values."""
        logging = LoggingConfig()
        assert logging.level == "INFO"
        assert logging.file is None
        assert logging.max_size == 10 * 1024 * 1024
        assert logging.backup_count == 5
    
    def test_valid_logging(self):
        """Test valid logging values."""
        logging = LoggingConfig(
            level="DEBUG",
            file=Path("/tmp/gittyup.log"),
            max_size=5 * 1024 * 1024,
            backup_count=3
        )
        assert logging.level == "DEBUG"
        assert logging.file == Path("/tmp/gittyup.log")
        assert logging.max_size == 5 * 1024 * 1024
        assert logging.backup_count == 3
    
    def test_invalid_logging_level(self):
        """Test invalid logging level."""
        with pytest.raises(ValidationError) as exc_info:
            LoggingConfig(level="INVALID")
        
        assert "Invalid logging level" in str(exc_info.value)


class TestGitConfig:
    """Test GitConfig model."""
    
    def test_default_git(self):
        """Test default git values."""
        git = GitConfig()
        assert git.timeout == 300
        assert git.skip_dirty is False
        assert git.parallel == 1
        assert git.retry_count == 3
        assert git.retry_delay == 1.0
    
    def test_valid_git(self):
        """Test valid git values."""
        git = GitConfig(
            timeout=600,
            skip_dirty=True,
            parallel=4,
            retry_count=5,
            retry_delay=2.0
        )
        assert git.timeout == 600
        assert git.skip_dirty is True
        assert git.parallel == 4
        assert git.retry_count == 5
        assert git.retry_delay == 2.0
    
    def test_invalid_git_values(self):
        """Test invalid git values."""
        with pytest.raises(ValidationError) as exc_info:
            GitConfig(timeout=0)
        
        assert "Value must be positive" in str(exc_info.value)
        
        with pytest.raises(ValidationError) as exc_info:
            GitConfig(retry_delay=-1.0)
        
        assert "Value must be positive" in str(exc_info.value)


class TestOutputConfig:
    """Test OutputConfig model."""
    
    def test_default_output(self):
        """Test default output values."""
        output = OutputConfig()
        assert output.verbose == 0
        assert output.quiet is False
        assert output.no_color is False
        assert output.json_output is False
        assert output.show_progress is True
        assert output.show_summary is True
    
    def test_valid_output(self):
        """Test valid output values."""
        output = OutputConfig(
            verbose=2,
            quiet=False,
            no_color=True,
            json_output=True,
            show_progress=False,
            show_summary=False
        )
        assert output.verbose == 2
        assert output.quiet is False
        assert output.no_color is True
        assert output.json_output is True
        assert output.show_progress is False
        assert output.show_summary is False
    
    def test_invalid_verbose(self):
        """Test invalid verbose level."""
        with pytest.raises(ValidationError) as exc_info:
            OutputConfig(verbose=5)
        
        assert "Verbosity level must be between 0 and 3" in str(exc_info.value)


class TestConfig:
    """Test main Config model."""
    
    def test_default_config(self):
        """Test default configuration."""
        config = Config()
        assert config.depth is None
        assert config.dry_run is False
        assert config.target_path is None
        assert isinstance(config.colors, ColorConfig)
        assert isinstance(config.filters, FilterConfig)
        assert isinstance(config.logging, LoggingConfig)
        assert isinstance(config.git, GitConfig)
        assert isinstance(config.output, OutputConfig)
    
    def test_valid_config(self):
        """Test valid configuration."""
        config = Config(
            depth=5,
            dry_run=True,
            target_path=Path("/tmp"),
            colors=ColorConfig(success="bright_green"),
            filters=FilterConfig(exclude_patterns=["**/test/**"]),
            logging=LoggingConfig(level="DEBUG"),
            git=GitConfig(timeout=600),
            output=OutputConfig(verbose=2)
        )
        assert config.depth == 5
        assert config.dry_run is True
        assert config.target_path == Path("/tmp")
        assert config.colors.success == "bright_green"
        assert config.filters.exclude_patterns == ["**/test/**"]
        assert config.logging.level == "DEBUG"
        assert config.git.timeout == 600
        assert config.output.verbose == 2
    
    def test_invalid_depth(self):
        """Test invalid depth value."""
        with pytest.raises(ValidationError) as exc_info:
            Config(depth=0)
        
        assert "Depth must be positive" in str(exc_info.value)
    
    def test_quiet_and_verbose_conflict(self):
        """Test that quiet and verbose cannot both be set."""
        with pytest.raises(ValidationError) as exc_info:
            Config(output=OutputConfig(quiet=True, verbose=1))
        
        assert "Cannot set both quiet and verbose modes" in str(exc_info.value)
    
    def test_json_output_auto_quiet(self):
        """Test that JSON output automatically sets quiet mode."""
        config = Config(output=OutputConfig(json_output=True, verbose=2))
        assert config.output.json_output is True
        assert config.output.verbose == 0
        assert config.output.quiet is True


class TestConfigFile:
    """Test ConfigFile model."""
    
    def test_default_config_file(self):
        """Test default config file."""
        config_file = ConfigFile()
        assert config_file.version == "1.0"
        assert isinstance(config_file.config, Config)
    
    def test_valid_config_file(self):
        """Test valid config file."""
        config = Config(depth=5, dry_run=True)
        config_file = ConfigFile(config=config, version="1.1")
        assert config_file.version == "1.1"
        assert config_file.config.depth == 5
        assert config_file.config.dry_run is True


class TestDEFAULT_CONFIG:
    """Test DEFAULT_CONFIG constant."""
    
    def test_default_config_constant(self):
        """Test that DEFAULT_CONFIG is properly initialized."""
        assert isinstance(DEFAULT_CONFIG, Config)
        assert DEFAULT_CONFIG.depth is None
        assert DEFAULT_CONFIG.dry_run is False
        assert DEFAULT_CONFIG.target_path is None
