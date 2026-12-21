from __future__ import annotations

import math
from pathlib import Path

try:
    import pytest
except ImportError:
    pytest = None

from c0_json import (
    load_json_strict,
    load_report_strict,
    atomic_write_json_strict,
)

def test_load_json_strict_valid():
    data = load_json_strict('{"key": "value", "number": 42}')
    assert data == {"key": "value", "number": 42}

def test_load_json_strict_rejects_duplicate_keys():
    bad_json = '{"a": 1, "a": 2}'
    try:
        load_json_strict(bad_json)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Duplicate JSON key detected" in str(e)

def test_load_json_strict_rejects_nan_and_infinity():
    for bad_const in ["NaN", "Infinity", "-Infinity"]:
        bad_json = f'{{"val": {bad_const}}}'
        try:
            load_json_strict(bad_json)
            assert False, f"Should have raised ValueError for {bad_const}"
        except ValueError as e:
            assert "Non-RFC 8259 JSON constant disallowed" in str(e)

def test_load_report_strict(tmp_path: Path | None = None):
    if tmp_path is None:
        import tempfile
        tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(tmp_dir.name)
    else:
        tmp_dir = None

    try:
        report_file = tmp_path / "report.json"
        report_file.write_text('{"meta": {}, "assertions": []}', encoding="utf-8")
        res = load_report_strict(report_file)
        assert isinstance(res, dict)
        assert "meta" in res
    finally:
        if tmp_dir:
            tmp_dir.cleanup()

def test_load_report_strict_invalid_type(tmp_path: Path | None = None):
    if tmp_path is None:
        import tempfile
        tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(tmp_dir.name)
    else:
        tmp_dir = None

    try:
        report_file = tmp_path / "report_array.json"
        report_file.write_text('[1, 2, 3]', encoding="utf-8")
        try:
            load_report_strict(report_file)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Archive report must be a JSON object" in str(e)
    finally:
        if tmp_dir:
            tmp_dir.cleanup()

def test_atomic_write_json_strict(tmp_path: Path | None = None):
    if tmp_path is None:
        import tempfile
        tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(tmp_dir.name)
    else:
        tmp_dir = None

    try:
        target = tmp_path / "output.json"
        data = {"status": "PASS", "value": 3.14}
        written_path = atomic_write_json_strict(data, target)
        assert written_path.exists()
        assert written_path == target.resolve()
        reloaded = load_json_strict(target)
        assert reloaded == data
    finally:
        if tmp_dir:
            tmp_dir.cleanup()

def test_atomic_write_json_strict_rejects_nan(tmp_path: Path | None = None):
    if tmp_path is None:
        import tempfile
        tmp_dir = tempfile.TemporaryDirectory()
        tmp_path = Path(tmp_dir.name)
    else:
        tmp_dir = None

    try:
        target = tmp_path / "output_bad.json"
        bad_data = {"val": float("nan")}
        try:
            atomic_write_json_strict(bad_data, target)
            assert False, "Should have raised ValueError for NaN"
        except ValueError:
            pass
        assert not target.exists()
    finally:
        if tmp_dir:
            tmp_dir.cleanup()

if __name__ == "__main__":
    test_load_json_strict_valid()
    test_load_json_strict_rejects_duplicate_keys()
    test_load_json_strict_rejects_nan_and_infinity()
    test_load_report_strict()
    test_load_report_strict_invalid_type()
    test_atomic_write_json_strict()
    test_atomic_write_json_strict_rejects_nan()
    print("ALL TEST FUNCTIONS PASSED SUCCESSFULLY!")
