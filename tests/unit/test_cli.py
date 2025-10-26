"""
Unit tests for CLI commands.
"""

from click.testing import CliRunner

from gittyup.cli.commands import cli


def test_cli_help():
    """Test that --help flag works."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Gitty Up" in result.output
    assert "Synchronize all your git repositories" in result.output


def test_cli_version():
    """Test that --version flag works."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_cli_basic_execution():
    """Test basic CLI execution."""
    runner = CliRunner()
    result = runner.invoke(cli, ["."])
    assert result.exit_code == 0
    assert "Gitty Up" in result.output
    assert "Found" in result.output or "No git repositories found" in result.output


def test_cli_dry_run_flag():
    """Test --dry-run flag is recognized."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--dry-run"])
    assert result.exit_code == 0
    assert "DRY RUN" in result.output


def test_cli_skip_dirty_flag():
    """Test --skip-dirty flag is accepted."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--skip-dirty"])
    assert result.exit_code == 0


def test_cli_depth_option():
    """Test --depth option is accepted."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--depth", "5"])
    assert result.exit_code == 0
    assert "Max depth: 5" in result.output

