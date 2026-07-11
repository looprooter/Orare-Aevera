"""Platform-safe file copy helpers (OBS-3G2-A)."""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

from buildlib.hash_utils import sha256_file


def safe_copy2(
    src: Path,
    dest: Path,
    *,
    retries: int = 5,
    retry_delay: float = 0.1,
    skip_identical: bool = True,
) -> bool:
    """
    Copy src to dest with temp-file + fsync + atomic replace.

    Returns True when a new copy was written, False when skipped (identical dest).
    Retries briefly when the destination is temporarily locked (Windows).
    """
    src = src.resolve()
    dest = dest.resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)

    if skip_identical and dest.is_file():
        if sha256_file(src) == sha256_file(dest):
            return False

    last_err: OSError | None = None
    for attempt in range(retries):
        tmp: Path | None = None
        try:
            fd, tmp_name = tempfile.mkstemp(
                dir=dest.parent,
                prefix=f".{dest.name}.",
                suffix=".tmp",
            )
            os.close(fd)
            tmp = Path(tmp_name)
            with src.open("rb") as src_file, tmp.open("wb") as dest_file:
                shutil.copyfileobj(src_file, dest_file)
                dest_file.flush()
                os.fsync(dest_file.fileno())
            os.replace(tmp, dest)
            tmp = None
            return True
        except (PermissionError, OSError) as exc:
            last_err = exc
            if tmp is not None:
                tmp.unlink(missing_ok=True)
            if attempt < retries - 1:
                time.sleep(retry_delay)
                continue
            raise
    if last_err is not None:
        raise last_err
    return True
