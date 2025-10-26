"""
Unit tests for CLI commands.
"""

from click.testing import CliRunner

from gittyup.cli.commands import main, pull, init, config_show


def test_cli_help():
    """Test that --help flag works."""
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "Gitty Up" in result.output
    assert "Synchronize all your git repositories" in result.output


def test_cli_version():
    """Test that --version flag works."""
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_pull_command_help():
    """Test that pull command help works."""
    runner = CliRunner()
    result = runner.invoke(main, ["pull", "--help"])
    assert result.exit_code == 0
    assert "Pull updates for all git repositories" in result.output


def test_pull_basic_execution():
    """Test basic pull command execution."""
    runner = CliRunner()
    result = runner.invoke(pull, ["."])
    assert result.exit_code == 0
    assert "Gitty Up" in result.output
    assert "Found" in result.output or "No git repositories found" in result.output


def test_pull_dry_run_flag():
    """Test --dry-run flag is recognized."""
    runner = CliRunner()
    result = runner.invoke(pull, ["--dry-run"])
    assert result.exit_code == 0
    assert "DRY RUN" in result.output


def test_pull_skip_dirty_flag():
    """Test --skip-dirty flag is accepted."""
    runner = CliRunner()
    result = runner.invoke(pull, ["--skip-dirty"])
    assert result.exit_code == 0


def test_pull_depth_option():
    """Test --depth option is accepted."""
    runner = CliRunner()
    result = runner.invoke(pull, ["--depth", "5"])
    assert result.exit_code == 0
    assert "Max depth: 5" in result.output


def test_init_command():
    """Test init command."""
    runner = CliRunner()
    result = runner.invoke(init, ["--format", "yaml"])
    assert result.exit_code == 0
    assert "Created configuration file" in result.output


def test_config_show_command():
    """Test config show command."""
    runner = CliRunner()
    result = runner.invoke(config_show, ["."])
    assert result.exit_code == 0
    assert "Current Configuration" in result.output

