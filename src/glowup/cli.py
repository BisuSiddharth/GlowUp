"""GlowUp command line: ``glowup --help``."""

from __future__ import annotations

import typer

from glowup import pipeline, sample_data
from glowup.config import get_settings
from glowup.load.staging import get_engine, init_db
from glowup.utils.logging import get_logger

app = typer.Typer(help="GlowUp: where messy data gets its glow up.", no_args_is_help=True)
OFFLINE = typer.Option(
    False, "--offline", help="Use the committed sample API payloads (no network)."
)


def _settings():
    s = get_settings()
    get_logger("glowup", s.log_level)
    return s


@app.command("init-db")
def init_db_cmd() -> None:
    """Create schemas, tables and views."""
    init_db(get_engine(_settings()))
    typer.echo("Database initialised.")


@app.command("sample-data")
def sample_data_cmd(seed: int = 42) -> None:
    """Regenerate the messy sample dataset in data/sample/."""
    s = _settings()
    typer.echo(sample_data.generate(s.sample_dir, seed=seed))


@app.command()
def extract(offline: bool = OFFLINE) -> None:
    """Pull API data into data/raw."""
    pipeline.extract(_settings(), offline=offline)


@app.command()
def transform() -> None:
    """Clean, enrich and validate; write data/processed."""
    typer.echo(pipeline.transform(_settings()))


@app.command()
def load() -> None:
    """Load data/processed into staging, then the warehouse."""
    typer.echo(pipeline.load(_settings()))


@app.command("run-all")
def run_all(offline: bool = OFFLINE) -> None:
    """Full pipeline: extract -> transform -> load."""
    typer.echo(pipeline.run_all(_settings(), offline=offline))


if __name__ == "__main__":
    app()
