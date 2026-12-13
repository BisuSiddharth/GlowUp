"""Load raw CSVs as strings so cleaning decides the types (not pandas guessing)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from glowup.utils.logging import get_logger

log = get_logger(__name__)


def find_file(name: str, raw_dir: Path, sample_dir: Path) -> Path:
    """Prefer data/raw/<name>; fall back to the committed sample in data/sample/."""
    raw = raw_dir / name
    if raw.exists():
        return raw
    log.info("%s not in %s, using the sample copy", name, raw_dir)
    return sample_dir / name


def read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    log.info("Read %s: %d rows", path.name, len(df))
    return df
