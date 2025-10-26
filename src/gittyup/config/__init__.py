"""Configuration management module for Gitty Up."""

from .schema import (
    Config,
    ConfigFile,
    ColorConfig,
    FilterConfig,
    LoggingConfig,
    GitConfig,
    OutputConfig,
    DEFAULT_CONFIG,
    CONFIG_FILE_NAMES,
    CONFIG_SEARCH_PATHS,
)
from .loader import ConfigLoader, load_config, create_default_config_file

__all__ = [
    "Config",
    "ConfigFile", 
    "ColorConfig",
    "FilterConfig",
    "LoggingConfig",
    "GitConfig",
    "OutputConfig",
    "DEFAULT_CONFIG",
    "CONFIG_FILE_NAMES",
    "CONFIG_SEARCH_PATHS",
    "ConfigLoader",
    "load_config",
    "create_default_config_file",
]