"""
Tests for configuration loader.
"""

import json
import tempfile
import pytest
from pathlib import Path
from unittest.mock import patch, mock_open

from gittyup.config.loader import ConfigLoader, load_config, create_default_config_file
from gittyup.config.schema import Config, DEFAULT_CONFIG
from gittyup.exceptions.errors import ConfigError


class TestConfigLoader:
    """Test ConfigLoader class."""
    
    def test_init(self):
        """Test ConfigLoader initialization."""
        loader = ConfigLoader()
        assert loader._loaded_configs == []
    
    def test_find_config_files_empty(self):
        """Test finding config files when none exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', [temp_path]):
                config_files = loader.find_config_files(temp_path)
                assert config_files == []
    
    def test_find_config_files_single(self):
        """Test finding a single config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / ".gittyup.yml"
            config_file.write_text("depth: 5\n")
            
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', []):
                config_files = loader.find_config_files(temp_path)
                assert len(config_files) == 1
                assert config_files[0] == config_file
    
    def test_find_config_files_multiple(self):
        """Test finding multiple config files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create multiple config files
            (temp_path / ".gittyup.yml").write_text("depth: 5\n")
            (temp_path / "gittyup.yaml").write_text("dry_run: true\n")
            
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', []):
                config_files = loader.find_config_files(temp_path)
                assert len(config_files) == 2
                # Should be ordered by CONFIG_FILE_NAMES
                assert config_files[0].name == ".gittyup.yml"
                assert config_files[1].name == "gittyup.yaml"
    
    def test_load_config_file_yaml(self):
        """Test loading YAML config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / "test.yml"
            config_file.write_text("""
depth: 5
dry_run: true
git:
  timeout: 600
  skip_dirty: true
""")
            
            loader = ConfigLoader()
            config_data = loader.load_config_file(config_file)
            
            assert config_data["depth"] == 5
            assert config_data["dry_run"] is True
            assert config_data["git"]["timeout"] == 600
            assert config_data["git"]["skip_dirty"] is True
    
    def test_load_config_file_json(self):
        """Test loading JSON config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / "test.json"
            config_data = {
                "depth": 5,
                "dry_run": True,
                "git": {
                    "timeout": 600,
                    "skip_dirty": True
                }
            }
            config_file.write_text(json.dumps(config_data))
            
            loader = ConfigLoader()
            loaded_data = loader.load_config_file(config_file)
            
            assert loaded_data["depth"] == 5
            assert loaded_data["dry_run"] is True
            assert loaded_data["git"]["timeout"] == 600
            assert loaded_data["git"]["skip_dirty"] is True
    
    def test_load_config_file_invalid_yaml(self):
        """Test loading invalid YAML config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / "test.yml"
            config_file.write_text("invalid: yaml: content: [")
            
            loader = ConfigLoader()
            with pytest.raises(ConfigError) as exc_info:
                loader.load_config_file(config_file)
            
            assert "Invalid YAML" in str(exc_info.value)
    
    def test_load_config_file_invalid_json(self):
        """Test loading invalid JSON config file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / "test.json"
            config_file.write_text('{"invalid": json}')
            
            loader = ConfigLoader()
            with pytest.raises(ConfigError) as exc_info:
                loader.load_config_file(config_file)
            
            assert "Invalid JSON" in str(exc_info.value)
    
    def test_load_config_file_unsupported_format(self):
        """Test loading unsupported format."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / "test.txt"
            config_file.write_text("some text")
            
            loader = ConfigLoader()
            with pytest.raises(ConfigError) as exc_info:
                loader.load_config_file(config_file)
            
            assert "Unsupported configuration file format" in str(exc_info.value)
    
    def test_merge_configs_empty(self):
        """Test merging empty config list."""
        loader = ConfigLoader()
        merged = loader.merge_configs([])
        assert merged == {}
    
    def test_merge_configs_single(self):
        """Test merging single config."""
        loader = ConfigLoader()
        config = {"depth": 5, "dry_run": True}
        merged = loader.merge_configs([config])
        assert merged == config
    
    def test_merge_configs_multiple(self):
        """Test merging multiple configs."""
        loader = ConfigLoader()
        configs = [
            {"depth": 5, "dry_run": True, "git": {"timeout": 300}},
            {"depth": 10, "git": {"timeout": 600, "skip_dirty": True}},
            {"filters": {"exclude_patterns": ["**/test/**"]}}
        ]
        merged = loader.merge_configs(configs)
        
        expected = {
            "depth": 10,  # Overridden by second config
            "dry_run": True,  # From first config
            "git": {
                "timeout": 600,  # Overridden by second config
                "skip_dirty": True  # From second config
            },
            "filters": {
                "exclude_patterns": ["**/test/**"]  # From third config
            }
        }
        assert merged == expected
    
    def test_deep_merge(self):
        """Test deep merging of nested dictionaries."""
        loader = ConfigLoader()
        base = {
            "git": {
                "timeout": 300,
                "skip_dirty": False
            },
            "output": {
                "verbose": 0
            }
        }
        override = {
            "git": {
                "timeout": 600
            },
            "filters": {
                "exclude_patterns": ["**/test/**"]
            }
        }
        
        merged = loader._deep_merge(base, override)
        
        expected = {
            "git": {
                "timeout": 600,  # Overridden
                "skip_dirty": False  # Preserved
            },
            "output": {
                "verbose": 0  # Preserved
            },
            "filters": {
                "exclude_patterns": ["**/test/**"]  # Added
            }
        }
        assert merged == expected
    
    def test_load_config_no_files(self):
        """Test loading config when no files exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            loader = ConfigLoader()
            config = loader.load_config(start_path=temp_path)
            
            # Should return default config
            assert isinstance(config, Config)
            assert config.depth is None
            assert config.dry_run is False
    
    def test_load_config_with_files(self):
        """Test loading config with files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / ".gittyup.yml"
            config_file.write_text("""
depth: 5
dry_run: true
git:
  timeout: 600
""")
            
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', [temp_path]):
                config = loader.load_config(start_path=temp_path)
                
                assert config.depth == 5
                assert config.dry_run is True
                assert config.git.timeout == 600
    
    def test_load_config_with_cli_overrides(self):
        """Test loading config with CLI overrides."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / ".gittyup.yml"
            config_file.write_text("""
depth: 5
dry_run: true
git:
  timeout: 600
""")
            
            cli_overrides = {
                "depth": 10,
                "git": {
                    "timeout": 900
                }
            }
            
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', [temp_path]):
                config = loader.load_config(start_path=temp_path, cli_overrides=cli_overrides)
                
                assert config.depth == 10  # Overridden by CLI
                assert config.dry_run is True  # From file
                assert config.git.timeout == 900  # Overridden by CLI
    
    def test_load_config_invalid_config(self):
        """Test loading invalid configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / ".gittyup.yml"
            config_file.write_text("""
depth: -1  # Invalid: depth must be positive
""")
            
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', [temp_path]):
                with pytest.raises(ConfigError) as exc_info:
                    loader.load_config(start_path=temp_path)
                
                assert "Failed to load configuration" in str(exc_info.value)
    
    def test_get_loaded_configs(self):
        """Test getting loaded config files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / ".gittyup.yml"
            config_file.write_text("depth: 5\n")
            
            loader = ConfigLoader()
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', []):
                loader.load_config(start_path=temp_path)
                
                loaded_configs = loader.get_loaded_configs()
                assert len(loaded_configs) == 1
                assert loaded_configs[0] == config_file
    
    def test_save_config_yaml(self):
        """Test saving config to YAML file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            output_file = temp_path / "output.yml"
            
            config = Config(depth=5, dry_run=True)
            loader = ConfigLoader()
            loader.save_config(config, output_file, "yaml")
            
            assert output_file.exists()
            content = output_file.read_text()
            assert "depth: 5" in content
            assert "dry_run: true" in content
    
    def test_save_config_json(self):
        """Test saving config to JSON file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            output_file = temp_path / "output.json"
            
            config = Config(depth=5, dry_run=True)
            loader = ConfigLoader()
            loader.save_config(config, output_file, "json")
            
            assert output_file.exists()
            content = output_file.read_text()
            data = json.loads(content)
            assert data["depth"] == 5
            assert data["dry_run"] is True
    
    def test_save_config_invalid_format(self):
        """Test saving config with invalid format."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            output_file = temp_path / "output.txt"
            
            config = Config()
            loader = ConfigLoader()
            with pytest.raises(ConfigError) as exc_info:
                loader.save_config(config, output_file, "txt")
            
            assert "Unsupported format" in str(exc_info.value)


class TestConvenienceFunctions:
    """Test convenience functions."""
    
    def test_load_config_function(self):
        """Test load_config convenience function."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            config_file = temp_path / ".gittyup.yml"
            config_file.write_text("depth: 5\n")
            
            # Mock the search paths to only include the temp directory
            with patch('gittyup.config.loader.CONFIG_SEARCH_PATHS', [temp_path]):
                config = load_config(start_path=temp_path)
                assert isinstance(config, Config)
                assert config.depth == 5
    
    def test_create_default_config_file(self):
        """Test create_default_config_file function."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            output_file = temp_path / "default.yml"
            
            create_default_config_file(output_file, "yaml")
            
            assert output_file.exists()
            content = output_file.read_text()
            assert "depth:" in content or "dry_run:" in content
