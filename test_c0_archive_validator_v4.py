from __future__ import annotations

import copy
import re
from pathlib import Path

try:
    import pytest
except ImportError:
    pytest = None

from c0_validator_v4 import (
    C0ErrorCode,
    _is_finite_number,
    load_json_strict,
    load_report_strict,
    load_schema_v2_1,
    validate_c0_report,
)

ARCHIVE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = ARCHIVE_DIR / "c0_archive_report.v2.1.schema.json"
REPORT_PATH = ARCHIVE_DIR / "rapport_c0.json"


def _get_base_schema() -> dict:
    return load_schema_v2_1(SCHEMA_PATH)


def _get_base_report() -> dict:
    return load_report_strict(REPORT_PATH)


if pytest is not None:
    @pytest.fixture
    def base_schema() -> dict:
        return _get_base_schema()

    @pytest.fixture
    def base_report() -> dict:
        return _get_base_report()


def _by_id(report: dict, aid: str) -> dict:
    for a in report["assertions"]:
        if a.get("id") == aid:
            return a
    raise KeyError(f"Assertion {aid} not found in report.")


# Helper for running tests cleanly with or without pytest
def _assert_raises_match(exc_type, pattern, func):
    try:
        func()
    except exc_type as exc:
        if not re.search(pattern, str(exc)):
            raise AssertionError(f"Expected pattern '{pattern}' in '{exc}'")
        return
    except Exception as exc:
        raise AssertionError(f"Expected {exc_type}, got {type(exc)}")
    else:
        raise AssertionError(f"Expected {exc_type} but no exception was raised.")


# 1. Tests unitaires de _is_finite_number
def test_is_finite_number_valid():
    assert _is_finite_number(0) is True
    assert _is_finite_number(42) is True
    assert _is_finite_number(-100) is True
    assert _is_finite_number(3.14159) is True
    assert _is_finite_number(1e-15) is True
    assert _is_finite_number(10**100) is True


def test_is_finite_number_invalid():
    assert _is_finite_number(True) is False
    assert _is_finite_number(False) is False
    assert _is_finite_number(None) is False
    assert _is_finite_number("42") is False
    assert _is_finite_number(float("nan")) is False
    assert _is_finite_number(float("inf")) is False
    assert _is_finite_number(float("-inf")) is False


# 2. Tests du parsage JSON strict (RFC 8259)
def test_strict_json_rejects_duplicates():
    bad_json = '{"key": 1, "key": 2}'
    if pytest is not None:
        with pytest.raises(ValueError, match=r"Duplicate JSON key detected: 'key'"):
            load_json_strict(bad_json)
    else:
        _assert_raises_match(ValueError, r"Duplicate JSON key detected: 'key'", lambda: load_json_strict(bad_json))


def test_strict_json_rejects_non_rfc_constants():
    bad_json = '{"value": NaN}'
    if pytest is not None:
        with pytest.raises(ValueError, match=r"Non-RFC 8259 JSON constant disallowed: 'NaN'"):
            load_json_strict(bad_json)
    else:
        _assert_raises_match(ValueError, r"Non-RFC 8259 JSON constant disallowed: 'NaN'", lambda: load_json_strict(bad_json))


# 3. Test de non-mutation des entrées
def test_non_mutation_input(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report_copy = copy.deepcopy(base_report)
    schema_copy = copy.deepcopy(base_schema)
    res = validate_c0_report(base_report, base_schema)
    assert res.is_valid
    assert base_report == report_copy
    assert base_schema == schema_copy


# 4. Tests des règles nominales et d'anomalies
def test_t01_archive_conforme(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    res = validate_c0_report(base_report, base_schema)
    assert res.is_valid
    assert res.all_issues == []


def test_t02_10_assertions(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    report["assertions"] = report["assertions"][:-1]
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.SCHEMA_INVALID in res.codes or C0ErrorCode.ASSERTION_COUNT in res.codes


def test_t03_12_assertions(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    extra = copy.deepcopy(report["assertions"][0])
    extra["id"] = "T-05"
    report["assertions"].append(extra)
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.SCHEMA_INVALID in res.codes or C0ErrorCode.ASSERTION_COUNT in res.codes


def test_t04_identifiant_duplique(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    report["assertions"][1]["id"] = "T-01"
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.ASSERTION_ID_DUPLICATE in res.codes


def test_t05_identifiant_absent(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    report["assertions"][0]["id"] = "X-99"
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.ASSERTION_ID_MISSING in res.codes


def test_t06_paire_dupliquee(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f01 = _by_id(report, "F-01")
    f01["observations_f01"].append(copy.deepcopy(f01["observations_f01"][0]))
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.PAIR_DUPLICATE in res.codes


def test_t07_paire_manquante(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f02 = _by_id(report, "F-02")
    f02["observations_f02"] = f02["observations_f02"][:-1]
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.PAIR_COVERAGE in res.codes


def test_t08_denominateur_inf_ou_egal_tau_den(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f02 = _by_id(report, "F-02")
    f02["observations_f02"][0]["norme_den_J0a_v1"] = 0.0005
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.DENOMINATOR_INVALID in res.codes


def test_t09_lower_bound_not_exceeded_f01(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f01 = _by_id(report, "F-01")
    f01["seuil_reference"] = 0.05
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.LOWER_BOUND_NOT_STRICTLY_EXCEEDED in res.codes


def test_t10_agregat_incoherent(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f02 = _by_id(report, "F-02")
    f02["valeur_mesuree"] = 0.999
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.AGGREGATE_MISMATCH in res.codes


def test_t11_statut_global_incoherent_avec_fail(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    report["assertions"][0]["statut"] = "FAIL"
    report["meta"]["statut_global"] = "PASS"
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.GLOBAL_STATUS_MISMATCH in res.codes


def test_t12_famille_incompatible(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    report["assertions"][0]["famille"] = "jauge"
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.FAMILY_MISMATCH in res.codes


def test_cloture_d6_missing_pentagonal_keys_rejected_e018(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    del report["cloture_d6"]["emergence"]
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.CLOSURE_KEYS_INVALID in res.codes


# 5. Batterie paramétrée de tests F-03 (finitude & gel métrologique)
def _run_f03_non_finite_test(invalid_val, base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f03 = _by_id(report, "F-03")
    f03["valeur_mesuree"] = invalid_val
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.SCHEMA_INVALID in res.codes or C0ErrorCode.MISSING_OR_NONFINITE_BOUND in res.codes


if pytest is not None:
    @pytest.mark.parametrize("invalid_val", [None, float("inf"), float("-inf"), True, False])
    def test_f03_non_finite_values_rejected_strictly(invalid_val, base_report, base_schema):
        _run_f03_non_finite_test(invalid_val, base_report, base_schema)
else:
    def test_f03_non_finite_values_rejected_strictly():
        for inv in [None, float("inf"), float("-inf"), True, False]:
            _run_f03_non_finite_test(inv)


def test_f03_business_layer_e013_isolated(base_report=None):
    """Vérifie l'émission spécifique de C0-E013 au niveau de la couche métier pour F-03."""
    if base_report is None: base_report = _get_base_report()
    report = copy.deepcopy(base_report)
    f03 = _by_id(report, "F-03")
    f03["valeur_mesuree"] = None
    permissive_schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object"
    }
    res = validate_c0_report(report, permissive_schema)
    assert C0ErrorCode.MISSING_OR_NONFINITE_BOUND in [item.code for item in res.business_issues]


def test_f03_val_le_seuil_rejected_after_reopening(base_report=None, base_schema=None):
    """Vérifie le rejet de F-03 lorsque la valeur mesurée ne dépasse pas strictement le seuil plancher (réouverture suite à P-19)."""
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    f03 = _by_id(report, "F-03")
    f03["valeur_mesuree"] = 1.0e-15  # <= seuil_reference (1.0e-12)
    res = validate_c0_report(report, base_schema)
    assert not res.is_valid
    assert C0ErrorCode.LOWER_BOUND_NOT_STRICTLY_EXCEEDED in res.codes


def test_archive_valide_avec_assertion_reserved(base_report=None, base_schema=None):
    if base_report is None: base_report = _get_base_report()
    if base_schema is None: base_schema = _get_base_schema()
    report = copy.deepcopy(base_report)
    entry = _by_id(report, "T-02")
    entry["statut"] = "RESERVED"
    entry["motif_reserve"] = "audit_differe"
    report["meta"]["statut_global"] = "RESERVED"
    res = validate_c0_report(report, base_schema)
    assert res.is_valid
    assert res.all_issues == []
