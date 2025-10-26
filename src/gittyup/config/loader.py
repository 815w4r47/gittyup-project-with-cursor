"""
Configuration file loader for Gitty Up.
"""

import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
import yaml

from .schema import Config, ConfigFile, CONFIG_FILE_NAMES, CONFIG_SEARCH_PATHS
from ..exceptions.errors import ConfigError

logger = logging.getLogger(__name__)


class ConfigLoader:
    """Handles loading and merging of configuration files."""
    
    def __init__(self):
        self._loaded_configs: List[Path] = []
    
    def find_config_files(self, start_path: Optional[Path] = None) -> List[Path]:
        """
        Find configuration files in search paths.
        
        Args:
            start_path: Optional starting path to search from
            
        Returns:
            List of found configuration file paths, ordered by precedence
        """
        config_files = []
        search_paths = [start_path] if start_path else []
        search_paths.extend(CONFIG_SEARCH_PATHS)
        
        for search_path in search_paths:
            if not search_path or not search_path.exists():
                continue
                
            for config_name in CONFIG_FILE_NAMES:
                config_path = search_path / config_name
                if config_path.exists() and config_path.is_file():
                    config_files.append(config_path)
                    logger.debug(f"Found config file: {config_path}")
        
        return config_files
    
    def load_config_file(self, config_path: Path) -> Dict[str, Any]:
        """
        Load a single configuration file.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            Parsed configuration dictionary
            
        Raises:
            ConfigError: If file cannot be loaded or parsed
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                if config_path.suffix.lower() in ['.yml', '.yaml']:
                    data = yaml.safe_load(f)
                elif config_path.suffix.lower() == '.json':
                    data = json.load(f)
                else:
                    raise ConfigError(f"Unsupported configuration file format: {config_path.suffix}")
            
            if data is None:
                data = {}
            
            logger.debug(f"Loaded config from {config_path}: {data}")
            return data
            
        except yaml.YAMLError as e:
            raise ConfigError(f"Invalid YAML in configuration file {config_path}: {e}")
        except json.JSONDecodeError as e:
            raise ConfigError(f"Invalid JSON in configuration file {config_path}: {e}")
        except Exception as e:
            raise ConfigError(f"Failed to load configuration file {config_path}: {e}")
    
    def merge_configs(self, configs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge multiple configuration dictionaries.
        
        Later configurations override earlier ones.
        
        Args:
            configs: List of configuration dictionaries
            
        Returns:
            Merged configuration dictionary
        """
        if not configs:
            return {}
        
        merged = configs[0].copy()
        
        for config in configs[1:]:
            merged = self._deep_merge(merged, config)
        
        return merged
    
    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deep merge two dictionaries.
        
        Args:
            base: Base dictionary
            override: Override dictionary
            
        Returns:
            Merged dictionary
        """
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def load_config(self, start_path: Optional[Path] = None, 
                   cli_overrides: Optional[Dict[str, Any]] = None) -> Config:
        """
        Load configuration from files and CLI overrides.
        
        Args:
            start_path: Optional starting path to search for config files
            cli_overrides: Optional CLI parameter overrides
            
        Returns:
            Final merged configuration
            
        Raises:
            ConfigError: If configuration cannot be loaded or is invalid
        """
        try:
            # Find configuration files
            config_files = self.find_config_files(start_path)
            self._loaded_configs = config_files
            
            # Load all configuration files
            configs = []
            for config_path in config_files:
                config_data = self.load_config_file(config_path)
                configs.append(config_data)
            
            # Merge all configurations
            merged_config = self.merge_configs(configs)
            
            # Apply CLI overrides
            if cli_overrides:
                merged_config = self._deep_merge(merged_config, cli_overrides)
            
            # Validate and create Config object
            config = Config(**merged_config)
            
            logger.info(f"Loaded configuration from {len(config_files)} file(s)")
            if config_files:
                logger.debug(f"Config files: {[str(f) for f in config_files]}")
            
            return config
            
        except Exception as e:
            if isinstance(e, ConfigError):
                raise
            raise ConfigError(f"Failed to load configuration: {e}")
    
    def get_loaded_configs(self) -> List[Path]:
        """Get list of loaded configuration files."""
        return self._loaded_configs.copy()
    
    def save_config(self, config: Config, file_path: Path, format: str = "yaml") -> None:
        """
        Save configuration to file.
        
        Args:
            config: Configuration to save
            file_path: Path to save to
            cli_overrides: Optional CLI parameter overrides
            format: File format ("yaml" or "json")
            
        Raises:
            ConfigError: If configuration cannot be saved
        """
        try:
            # Create directory if it doesn't exist
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert to dictionary
            config_dict = config.model_dump()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                if format.lower() == "yaml":
                    yaml.dump(config_dict, f, default_flow_style=False, indent=2)
                elif format.lower() == "json":
                    json.dump(config_dict, f, indent=2)
                else:
                    raise ConfigError(f"Unsupported format: {format}")
            
            logger.info(f"Saved configuration to {file_path}")
            
        except Exception as e:
            raise ConfigError(f"Failed to save configuration to {file_path}: {e}")


def load_config(start_path: Optional[Path] = None, 
               cli_overrides: Optional[Dict[str, Any]] = None) -> Config:
    """
    Convenience function to load configuration.
    
    Args:
        start_path: Optional starting path to search for config files
        cli_overrides: Optional CLI parameter overrides
        
    Returns:
        Loaded configuration
    """
    loader = ConfigLoader()
    return loader.load_config(start_path, cli_overrides)


def create_default_config_file(file_path: Path, format: str = "yaml") -> None:
    """
    Create a default configuration file.
    
    Args:
        file_path: Path to create the file
        format: File format ("yaml" or "json")
    """
    from .schema import DEFAULT_CONFIG
    
    loader = ConfigLoader()
    loader.save_config(DEFAULT_CONFIG, file_path, format)
