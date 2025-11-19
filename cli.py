#!/usr/bin/env python3
"""Command-line interface for RAG Docs application."""
import click
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress

from src.config import Config
from src.database import VectorStore
from src.ingestion import FolderManager

console = Console()


@click.group()
@click.pass_context
def cli(ctx):
    """RAG Docs - Manage your documentation collections for Claude Code."""
    ctx.ensure_object(dict)
    ctx.obj['config'] = Config()
    ctx.obj['vector_store'] = VectorStore(str(ctx.obj['config'].db_path))
    ctx.obj['folder_manager'] = FolderManager(ctx.obj['config'], ctx.obj['vector_store'])


@cli.command()
@click.argument('name')
@click.argument('path')
@click.option('--description', '-d', help='Description of the documentation area')
@click.option('--index', '-i', is_flag=True, help='Index the folder immediately')
@click.option('--exclude', '-e', multiple=True, help='Glob patterns to exclude')
@click.pass_context
def add(ctx, name, path, description, index, exclude):
    """Add a new documentation folder area."""
    try:
        config = ctx.obj['config']

        # Expand home directory and make absolute
        path = str(Path(path).expanduser().resolve())

        console.print(f"[bold]Adding area:[/bold] {name}")
        console.print(f"[bold]Path:[/bold] {path}")

        area = config.add_area(name, path, description)

        console.print(f"[green]✓[/green] Area '{name}' added successfully!")

        if index:
            console.print(f"\n[bold]Indexing folder...[/bold]")
            folder_manager = ctx.obj['folder_manager']

            with Progress() as progress:
                task = progress.add_task("[cyan]Indexing...", total=None)
                count = folder_manager.index_folder(
                    area,
                    exclude_patterns=list(exclude) if exclude else None
                )
                progress.update(task, completed=True)

            console.print(f"[green]✓[/green] Indexed {count} document chunks")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.argument('name')
@click.option('--force', '-f', is_flag=True, help='Force re-indexing')
@click.option('--exclude', '-e', multiple=True, help='Glob patterns to exclude')
@click.pass_context
def index(ctx, name, force, exclude):
    """Index or re-index a documentation area."""
    try:
        config = ctx.obj['config']
        folder_manager = ctx.obj['folder_manager']

        area = config.get_area(name)
        if not area:
            console.print(f"[red]Error:[/red] Area '{name}' not found")
            raise click.Abort()

        console.print(f"[bold]Indexing area:[/bold] {name}")

        with Progress() as progress:
            task = progress.add_task("[cyan]Processing documents...", total=None)
            count = folder_manager.index_folder(
                area,
                force=force,
                exclude_patterns=list(exclude) if exclude else None
            )
            progress.update(task, completed=True)

        if count > 0:
            console.print(f"[green]✓[/green] Indexed {count} document chunks")
        else:
            console.print("[yellow]No new documents indexed[/yellow]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.pass_context
def list(ctx):
    """List all documentation areas."""
    config = ctx.obj['config']
    vector_store = ctx.obj['vector_store']

    areas = config.list_areas()

    if not areas:
        console.print("[yellow]No documentation areas configured.[/yellow]")
        console.print("\nUse 'cli.py add <name> <path>' to add a folder.")
        return

    table = Table(title="Documentation Areas")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Path", style="magenta")
    table.add_column("Documents", justify="right", style="green")
    table.add_column("Description", style="white")

    for area in areas:
        doc_count = vector_store.get_collection_count(area.collection_name)
        table.add_row(
            area.name,
            area.path,
            str(doc_count),
            area.description or "-"
        )

    console.print(table)


@cli.command()
@click.argument('name')
@click.confirmation_option(prompt='Are you sure you want to remove this area?')
@click.pass_context
def remove(ctx, name):
    """Remove a documentation area."""
    try:
        config = ctx.obj['config']
        folder_manager = ctx.obj['folder_manager']

        area = config.get_area(name)
        if not area:
            console.print(f"[red]Error:[/red] Area '{name}' not found")
            raise click.Abort()

        # Delete from vector store
        folder_manager.delete_folder_index(name)

        # Remove from config
        config.remove_area(name)

        console.print(f"[green]✓[/green] Area '{name}' removed successfully")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.argument('name')
@click.argument('query')
@click.option('--max-results', '-n', default=5, help='Maximum number of results')
@click.pass_context
def query(ctx, name, query, max_results):
    """Query a documentation area."""
    try:
        config = ctx.obj['config']
        vector_store = ctx.obj['vector_store']

        area = config.get_area(name)
        if not area:
            console.print(f"[red]Error:[/red] Area '{name}' not found")
            raise click.Abort()

        console.print(f"[bold]Querying area:[/bold] {name}")
        console.print(f"[bold]Query:[/bold] {query}\n")

        results = vector_store.query(
            area.collection_name,
            query,
            n_results=max_results
        )

        if not results['documents']:
            console.print("[yellow]No results found[/yellow]")
            return

        for i, (doc, meta, dist) in enumerate(zip(
            results['documents'],
            results['metadatas'],
            results['distances']
        ), 1):
            console.print(f"[bold cyan]Result {i}[/bold cyan] (Score: {1-dist:.2f})")
            console.print(f"[dim]Source: {meta.get('source', 'Unknown')}[/dim]")
            console.print(doc[:500] + "..." if len(doc) > 500 else doc)
            console.print()

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()


@cli.command()
@click.pass_context
def info(ctx):
    """Show system information."""
    config = ctx.obj['config']
    vector_store = ctx.obj['vector_store']

    console.print("[bold]RAG Docs System Information[/bold]\n")
    console.print(f"[bold]Database Path:[/bold] {config.db_path}")
    console.print(f"[bold]Config Path:[/bold] {config.config_path}")

    areas = config.list_areas()
    console.print(f"[bold]Total Areas:[/bold] {len(areas)}")

    total_docs = sum(
        vector_store.get_collection_count(area.collection_name)
        for area in areas
    )
    console.print(f"[bold]Total Documents:[/bold] {total_docs} chunks")

    collections = vector_store.list_collections()
    console.print(f"[bold]Collections:[/bold] {len(collections)}")


if __name__ == '__main__':
    cli()
