from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

def _json_strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    d: dict[str, Any] = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"Duplicate JSON key detected: {k!r}")
        d[k] = v
    return d

def _reject_constant(constant_str: str) -> None:
    raise ValueError(f"Non-RFC 8259 JSON constant disallowed: {constant_str!r}")

def load_json_strict(source: str | Path | bytes) -> Any:
    """Load JSON strictly conforming to RFC 8259.
    
    Rejects duplicate keys and non-standard constants (NaN, Infinity, -Infinity).
    """
    if isinstance(source, Path):
        text = source.read_text(encoding="utf-8")
    elif isinstance(source, bytes):
        text = source.decode("utf-8")
    else:
        text = str(source)
    return json.loads(
        text,
        object_pairs_hook=_json_strict_pairs_hook,
        parse_constant=_reject_constant,
    )

def load_report_strict(path: Path | str) -> dict[str, Any]:
    """Load a C0 archive report JSON file strictly as a dictionary."""
    p = Path(path) if isinstance(path, str) else path
    data = load_json_strict(p)
    if not isinstance(data, dict):
        raise ValueError("Archive report must be a JSON object.")
    return data

def atomic_write_json_strict(data: Any, target_path: Path | str, indent: int = 2) -> Path:
    """Safely write JSON data to target_path using an atomic write pattern.
    
    1. Formats JSON to text adhering to RFC 8259.
    2. Writes to a temporary file in the target path directory.
    3. Flushes and executes fsync to guarantee disk persistence.
    4. Atomically replaces target_path with os.replace.
    """
    path = Path(target_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Format JSON string (dumps raises ValueError on NaN/Inf if allow_nan=False)
    json_str = json.dumps(data, indent=indent, ensure_ascii=False, allow_nan=False)
    
    temp_fd, temp_path_str = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".tmp_{path.name}_",
        suffix=".tmp"
    )
    temp_path = Path(temp_path_str)
    
    try:
        with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
            f.write(json_str)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise
        
    return path
