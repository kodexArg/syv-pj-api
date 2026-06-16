#!/usr/bin/env python3
"""Stage the Worker bundle: copy the engine package and the catalog into worker/src/.

The Worker is a self-contained bundle (wrangler uploads the files under `main`'s
directory). Rather than duplicate sources in git, `worker/src/personajes` and
`worker/src/resources` are GENERATED here from the single sources of truth:
  - the engine package at `../src/personajes`
  - the catalog submodule at `../vendor/syv-pj/resources` (ADR-008)

Run before every deploy:  uv run python worker/build.py && (cd worker && \
    uvx --from workers-py pywrangler deploy)

ADR-009.
"""

from __future__ import annotations

import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DST = HERE / "src"


def _sync(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "_*.md")
    )
    print(f"staged {dst.relative_to(REPO)}  <-  {src.relative_to(REPO)}")


def main() -> None:
    _sync(REPO / "src" / "personajes", DST / "personajes")
    _sync(REPO / "vendor" / "syv-pj" / "resources", DST / "resources")


if __name__ == "__main__":
    main()
