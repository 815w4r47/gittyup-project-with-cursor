"""
CLI commands for Gitty Up.
"""

import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from gittyup import __version__
from gittyup.core.repo_manager import RepositoryManager
from gittyup.config import load_config, Config
from gittyup.exceptions.errors import (
    GittyUpError,
    ConfigError,
    ScanError,
    GitOperationError,
    GitNotFoundError,
    NotAGitRepoError,
    PullFailedError,
    TimeoutError,
    AuthenticationError,
    NetworkError,
    DirtyRepoError,
    MergeConflictError,
    ValidationError,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    handlers=[
        logging.FileHandler('gittyup.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

console = Console()


def setup_logging(config: Config) -> None:
    """Configure logging based on configuration."""
    # Set up logging level
    if config.output.quiet:
        level = logging.ERROR
    elif config.output.verbose == 1:
        level = logging.INFO
    elif config.output.verbose >= 2:
        level = logging.DEBUG
    else:
        level = logging.WARNING
    
    # Configure logging
    handlers = [logging.StreamHandler()]
    
    if config.logging.file:
        handlers.append(logging.FileHandler(config.logging.file))
    
    logging.basicConfig(
        level=level,
        format=config.logging.format,
        handlers=handlers
    )
    
    logging.getLogger().setLevel(level)


def create_cli_overrides(
    path: Optional[str],
    depth: Optional[int],
    dry_run: bool,
    skip_dirty: bool,
    timeout: int,
    verbose: int,
    quiet: bool,
    no_color: bool,
    **kwargs
) -> Dict[str, Any]:
    """Convert CLI parameters to configuration overrides."""
    overrides = {}
    
    # Core settings
    if path is not None:
        overrides["target_path"] = Path(path).resolve()
    if depth is not None:
        overrides["depth"] = depth
    if dry_run:
        overrides["dry_run"] = dry_run
    
    # Git settings
    git_overrides = {}
    if skip_dirty:
        git_overrides["skip_dirty"] = skip_dirty
    if timeout != 300:  # Only override if different from default
        git_overrides["timeout"] = timeout
    if git_overrides:
        overrides["git"] = git_overrides
    
    # Output settings
    output_overrides = {}
    if verbose > 0:
        output_overrides["verbose"] = verbose
    if quiet:
        output_overrides["quiet"] = quiet
    if no_color:
        output_overrides["no_color"] = no_color
    if output_overrides:
        overrides["output"] = output_overrides
    
    return overrides


def display_welcome() -> None:
    """Display welcome message."""
    console.print("[bold cyan]Gitty Up[/bold cyan] - Synchronizing repositories 🚀")
    console.print()


def display_configuration(target_path: Path, depth: Optional[int], dry_run: bool, 
                         skip_dirty: bool, timeout: int) -> None:
    """Display current configuration."""
    console.print(f"[dim]Scanning:[/dim] {target_path}")
    if depth:
        console.print(f"[dim]Max depth:[/dim] {depth}")
    if dry_run:
        console.print("[yellow]DRY RUN MODE[/yellow] - No changes will be made")
    if skip_dirty:
        console.print("[dim]Skipping repositories with uncommitted changes[/dim]")
    console.print(f"[dim]Timeout:[/dim] {timeout}s")
    console.print()


def display_scan_results(scan_result) -> None:
    """Display scan results."""
    if scan_result.repository_count == 0:
        console.print("[yellow]⚠️  No git repositories found[/yellow]")
        console.print(f"Searched in: {scan_result.repositories[0].path.parent if scan_result.repositories else 'unknown'}")
        return
    
    console.print(f"[green]✓[/green] Found {scan_result.repository_count} repositories")
    
    if scan_result.has_errors:
        console.print(f"[yellow]⚠️  {len(scan_result.errors)} warnings during scan[/yellow]")
        for error in scan_result.errors[:3]:  # Show first 3 errors
            console.print(f"  [dim]{error}[/dim]")
        if len(scan_result.errors) > 3:
            console.print(f"  [dim]... and {len(scan_result.errors) - 3} more[/dim]")
    
    console.print()


def display_repository_status(repositories) -> None:
    """Display repository status before pulling."""
    if not repositories:
        return
    
    table = Table(title="Repository Status", show_header=True, header_style="bold magenta")
    table.add_column("Repository", style="cyan", no_wrap=True)
    table.add_column("Branch", style="green")
    table.add_column("Status", style="yellow")
    table.add_column("Remotes", style="blue")
    
    for repo in repositories:
        status = "dirty" if repo.is_dirty else "clean"
        remotes = ", ".join(repo.remotes) if repo.remotes else "none"
        table.add_row(
            repo.name,
            repo.current_branch or "unknown",
            status,
            remotes
        )
    
    console.print(table)
    console.print()


def display_pull_progress(repositories, pull_results) -> None:
    """Display pull progress with progress bar."""
    if not repositories:
        return
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Pulling repositories...", total=len(repositories))
        
        for i, (repo, result) in enumerate(zip(repositories, pull_results)):
            # Update progress
            progress.update(task, advance=1, description=f"Pulling {repo.name}...")
            
            # Display result
            if result.success:
                if result.skipped:
                    console.print(f"[yellow]⊘[/yellow] {repo.name}: {result.message}")
                elif result.updated:
                    console.print(f"[green]✓[/green] {repo.name}: Updated")
                else:
                    console.print(f"[blue]✓[/blue] {repo.name}: Already up to date")
            else:
                console.print(f"[red]✗[/red] {repo.name}: {result.error}")


def display_summary(summary) -> None:
    """Display final summary."""
    console.print()
    
    # Create summary panel
    summary_text = Text()
    summary_text.append(f"Total repositories: {summary.total_repos}\n", style="bold")
    
    if summary.successful > 0:
        summary_text.append(f"✓ Successful: {summary.successful}\n", style="green")
    if summary.updated > 0:
        summary_text.append(f"  • Updated: {summary.updated}\n", style="green")
    if summary.up_to_date > 0:
        summary_text.append(f"  • Up to date: {summary.up_to_date}\n", style="blue")
    
    if summary.skipped > 0:
        summary_text.append(f"⊘ Skipped: {summary.skipped}\n", style="yellow")
    
    if summary.failed > 0:
        summary_text.append(f"✗ Failed: {summary.failed}\n", style="red")
        if summary.failed_repos:
            summary_text.append(f"  • {', '.join(summary.failed_repos)}\n", style="red")
    
    summary_text.append(f"\nDuration: {summary.duration:.1f}s", style="dim")
    
    panel = Panel(summary_text, title="Summary", border_style="green" if not summary.has_failures else "red")
    console.print(panel)


def handle_errors(e: Exception) -> int:
    """Handle different types of errors and return appropriate exit code."""
    if isinstance(e, GitNotFoundError):
        console.print(f"[red]❌ Error:[/red] {e.message}")
        console.print()
        console.print("[yellow]💡 Solution:[/yellow]")
        console.print(e.suggestion)
        return 1
    
    elif isinstance(e, (NotAGitRepoError, InvalidPathError)):
        console.print(f"[red]❌ Error:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 2
    
    elif isinstance(e, (PullFailedError, AuthenticationError, NetworkError, MergeConflictError)):
        console.print(f"[red]❌ Git operation failed:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 3
    
    elif isinstance(e, TimeoutError):
        console.print(f"[red]❌ Operation timed out:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 3
    
    elif isinstance(e, DirtyRepoError):
        console.print(f"[yellow]⚠️  Repository has uncommitted changes:[/yellow] {e.message}")
        console.print("[yellow]💡 Use --skip-dirty to skip repositories with changes[/yellow]")
        return 0  # Not a fatal error
    
    elif isinstance(e, (ConfigError, ValidationError)):
        console.print(f"[red]❌ Configuration error:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 1
    
    elif isinstance(e, ScanError):
        console.print(f"[red]❌ Scan error:[/red] {e.message}")
        if e.suggestion:
            console.print(f"[yellow]💡 Solution:[/yellow] {e.suggestion}")
        return 2
    
    elif isinstance(e, KeyboardInterrupt):
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        return 130
    
    else:
        console.print(f"[red]❌ Unexpected error:[/red] {e}")
        logger.exception("Unexpected error occurred")
        console.print("[yellow]💡 Please report this bug with the log file: gittyup.log[/yellow]")
        return 99


@click.command()
@click.version_option(version=__version__, prog_name="gittyup")
@click.argument("path", type=click.Path(exists=True), required=False, default=".")
@click.option(
    "--depth",
    type=int,
    default=None,
    help="Maximum depth to scan (default: unlimited)",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would happen without doing it",
)
@click.option(
    "--skip-dirty",
    is_flag=True,
    help="Skip repositories with uncommitted changes",
)
@click.option(
    "--timeout",
    type=int,
    default=300,
    help="Timeout for each git pull in seconds (default: 300)",
)
@click.option(
    "--verbose",
    "-v",
    count=True,
    help="Increase output verbosity (can be used multiple times)",
)
@click.option(
    "--quiet",
    "-q",
    is_flag=True,
    help="Decrease output verbosity",
)
@click.option(
    "--no-color",
    is_flag=True,
    help="Disable colored output",
)
def cli_original(
    path: str,
    depth: Optional[int],
    dry_run: bool,
    skip_dirty: bool,
    timeout: int,
    verbose: int,
    quiet: bool,
    no_color: bool,
) -> None:
    """
    Gitty Up - Synchronize all your git repositories with one command.

    Recursively scans PATH for git repositories and executes 'git pull --all'
    on each one. If PATH is not provided, uses the current directory.

    Examples:

        \b
        # Update all repos in current directory
        $ gittyup

        \b
        # Update repos in specific directory
        $ gittyup /path/to/projects

        \b
        # Dry run to see what would happen
        $ gittyup --dry-run

        \b
        # Skip repos with uncommitted changes
        $ gittyup --skip-dirty
    """
    try:
        # Create CLI overrides
        cli_overrides = create_cli_overrides(
            path=path,
            depth=depth,
            dry_run=dry_run,
            skip_dirty=skip_dirty,
            timeout=timeout,
            verbose=verbose,
            quiet=quiet,
            no_color=no_color,
        )
        
        # Load configuration
        target_path = Path(path).resolve() if path else Path.cwd()
        config = load_config(start_path=target_path, cli_overrides=cli_overrides)
        
        # Setup logging
        setup_logging(config)
        
        # Disable colors if requested
        if config.output.no_color:
            console.no_color = True

        # Display welcome
        display_welcome()

        # Use config values
        final_path = config.target_path or target_path

        # Display configuration
        display_configuration(final_path, config.depth, config.dry_run, 
                             config.git.skip_dirty, config.git.timeout)

        # Initialize repository manager
        manager = RepositoryManager(
            max_depth=config.depth,
            timeout=config.git.timeout,
            dry_run=config.dry_run,
            skip_dirty=config.git.skip_dirty,
        )

        # Scan for repositories
        console.print("[cyan]Scanning for repositories...[/cyan]")
        scan_result, pull_results, summary = manager.scan_and_pull(final_path)
        
        # Display scan results
        display_scan_results(scan_result)
        
        if scan_result.repository_count == 0:
            sys.exit(0)

        # Display repository status
        if config.output.verbose >= 1:
            display_repository_status(scan_result.repositories)

        # Display pull progress
        if not config.dry_run:
            display_pull_progress(scan_result.repositories, pull_results)
        else:
            console.print("[yellow]DRY RUN:[/yellow] Would pull the following repositories:")
            for repo in scan_result.repositories:
                console.print(f"  • {repo.name}")

        # Display summary
        display_summary(summary)

        # Exit with appropriate code
        if summary.has_failures:
            sys.exit(3)
        else:
            sys.exit(0)

    except Exception as e:
        exit_code = handle_errors(e)
        sys.exit(exit_code)


@click.group(invoke_without_command=True)
@click.version_option(version=__version__, prog_name="gittyup")
@click.pass_context
def main(ctx) -> None:
    """Gitty Up - Synchronize all your git repositories with one command."""
    if ctx.invoked_subcommand is None:
        # If no subcommand was invoked, run the pull command with default arguments
        ctx.invoke(pull, path=".", depth=None, dry_run=False, skip_dirty=False, 
                  timeout=300, verbose=0, quiet=False, no_color=False)


@main.command()
@click.argument("path", type=click.Path(exists=True), required=False, default=".")
@click.option(
    "--depth",
    type=int,
    default=None,
    help="Maximum depth to scan (default: unlimited)",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would happen without doing it",
)
@click.option(
    "--skip-dirty",
    is_flag=True,
    help="Skip repositories with uncommitted changes",
)
@click.option(
    "--timeout",
    type=int,
    default=300,
    help="Timeout for each git pull in seconds (default: 300)",
)
@click.option(
    "--verbose",
    "-v",
    count=True,
    help="Increase output verbosity (can be used multiple times)",
)
@click.option(
    "--quiet",
    "-q",
    is_flag=True,
    help="Decrease output verbosity",
)
@click.option(
    "--no-color",
    is_flag=True,
    help="Disable colored output",
)
def pull(
    path: str,
    depth: Optional[int],
    dry_run: bool,
    skip_dirty: bool,
    timeout: int,
    verbose: int,
    quiet: bool,
    no_color: bool,
) -> None:
    """
    Pull updates for all git repositories.

    Recursively scans PATH for git repositories and executes 'git pull --all'
    on each one. If PATH is not provided, uses the current directory.

    Examples:

        \b
        # Update all repos in current directory
        $ gittyup pull

        \b
        # Update repos in specific directory
        $ gittyup pull /path/to/projects

        \b
        # Dry run to see what would happen
        $ gittyup pull --dry-run

        \b
        # Skip repos with uncommitted changes
        $ gittyup pull --skip-dirty
    """
    try:
        # Create CLI overrides
        cli_overrides = create_cli_overrides(
            path=path,
            depth=depth,
            dry_run=dry_run,
            skip_dirty=skip_dirty,
            timeout=timeout,
            verbose=verbose,
            quiet=quiet,
            no_color=no_color,
        )
        
        # Load configuration
        target_path = Path(path).resolve() if path else Path.cwd()
        config = load_config(start_path=target_path, cli_overrides=cli_overrides)
        
        # Setup logging
        setup_logging(config)
        
        # Disable colors if requested
        if config.output.no_color:
            console.no_color = True

        # Display welcome
        display_welcome()

        # Use config values
        final_path = config.target_path or target_path

        # Display configuration
        display_configuration(final_path, config.depth, config.dry_run, 
                             config.git.skip_dirty, config.git.timeout)

        # Initialize repository manager
        manager = RepositoryManager(
            max_depth=config.depth,
            timeout=config.git.timeout,
            dry_run=config.dry_run,
            skip_dirty=config.git.skip_dirty,
        )

        # Scan for repositories
        console.print("[cyan]Scanning for repositories...[/cyan]")
        scan_result, pull_results, summary = manager.scan_and_pull(final_path)
        
        # Display scan results
        display_scan_results(scan_result)
        
        if scan_result.repository_count == 0:
            sys.exit(0)

        # Display repository status
        if config.output.verbose >= 1:
            display_repository_status(scan_result.repositories)

        # Display pull progress
        if not config.dry_run:
            display_pull_progress(scan_result.repositories, pull_results)
        else:
            console.print("[yellow]DRY RUN:[/yellow] Would pull the following repositories:")
            for repo in scan_result.repositories:
                console.print(f"  • {repo.name}")

        # Display summary
        display_summary(summary)

        # Exit with appropriate code
        if summary.has_failures:
            sys.exit(3)
        else:
            sys.exit(0)

    except Exception as e:
        exit_code = handle_errors(e)
        sys.exit(exit_code)


@main.command()
@click.option(
    "--format",
    type=click.Choice(["yaml", "json"]),
    default="yaml",
    help="Configuration file format",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Output file path (default: .gittyup.yml in current directory)",
)
def init(format: str, output: Optional[str]) -> None:
    """Create a default configuration file."""
    from gittyup.config import create_default_config_file
    
    if output:
        output_path = Path(output)
    else:
        output_path = Path.cwd() / f".gittyup.{format}"
    
    try:
        create_default_config_file(output_path, format)
        console.print(f"[green]✓[/green] Created configuration file: {output_path}")
        console.print(f"[dim]Edit this file to customize your settings[/dim]")
    except Exception as e:
        console.print(f"[red]✗[/red] Failed to create configuration file: {e}")
        sys.exit(1)


@main.command()
@click.argument("path", type=click.Path(exists=True), required=False, default=".")
def config_show(path: str) -> None:
    """Show current configuration."""
    try:
        target_path = Path(path).resolve()
        config = load_config(start_path=target_path)
        
        console.print("[bold cyan]Current Configuration:[/bold cyan]")
        console.print()
        
        # Core settings
        console.print("[bold]Core Settings:[/bold]")
        console.print(f"  Target path: {config.target_path or target_path}")
        console.print(f"  Max depth: {config.depth or 'unlimited'}")
        console.print(f"  Dry run: {config.dry_run}")
        console.print()
        
        # Git settings
        console.print("[bold]Git Settings:[/bold]")
        console.print(f"  Timeout: {config.git.timeout}s")
        console.print(f"  Skip dirty: {config.git.skip_dirty}")
        console.print(f"  Parallel: {config.git.parallel}")
        console.print(f"  Retry count: {config.git.retry_count}")
        console.print()
        
        # Output settings
        console.print("[bold]Output Settings:[/bold]")
        console.print(f"  Verbose: {config.output.verbose}")
        console.print(f"  Quiet: {config.output.quiet}")
        console.print(f"  No color: {config.output.no_color}")
        console.print(f"  JSON output: {config.output.json_output}")
        console.print()
        
        # Filter settings
        if config.filters.include_patterns or config.filters.exclude_patterns:
            console.print("[bold]Filter Settings:[/bold]")
            if config.filters.include_patterns:
                console.print(f"  Include patterns: {', '.join(config.filters.include_patterns)}")
            if config.filters.exclude_patterns:
                console.print(f"  Exclude patterns: {', '.join(config.filters.exclude_patterns)}")
            console.print()
        
    except Exception as e:
        console.print(f"[red]✗[/red] Failed to show configuration: {e}")
        sys.exit(1)


# For backward compatibility, make 'cli' the default command
cli = main


if __name__ == "__main__":
    main()

