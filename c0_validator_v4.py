from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import jsonschema
from jsonschema import Draft7Validator

DRAFT07_SCHEMA_URI = "http://json-schema.org/draft-07/schema#"
SCHEMA_PATH = Path(__file__).parent / "c0_archive_report.v2.1.schema.json"

EXPECTED_IDS: frozenset[str] = frozenset({
    "T-01", "T-02", "T-03", "T-04",
    "G-01", "G-02", "G-03", "G-04",
    "F-01", "F-02", "F-03"
})

EXPECTED_FAMILIES: dict[str, str] = {
    "T-01": "typage", "T-02": "typage", "T-03": "typage", "T-04": "typage",
    "G-01": "jauge", "G-02": "jauge", "G-03": "jauge", "G-04": "jauge",
    "F-01": "falsification", "F-02": "falsification", "F-03": "falsification"
}

EXPECTED_ORIENTATIONS: frozenset[str] = frozenset({"K_a", "K_b_rev"})
EXPECTED_SEEDS: frozenset[int] = frozenset({42, 99, 123})
REFERENCE_TAU_DEN: float = 0.001

EXPECTED_THRESHOLDS: dict[str, float] = {
    "T-01": 0.0, "T-02": 0.0, "T-03": 0.0, "T-04": 0.0,
    "G-01": 1.0e-13, "G-02": 1.0e-11, "G-03": 1.0e-6, "G-04": 1.05,
    "F-01": 1.0e-12, "F-02": 1.0e-7, "F-03": 1.0e-12
}

CLOSURE_KEYS: frozenset[str] = frozenset({
    "structure", "flux", "topologie", "semantique", "emergence"
})


class C0ErrorCode:
    SCHEMA_INVALID = "C0-E001"
    ASSERTION_COUNT = "C0-E002"
    ASSERTION_ID_DUPLICATE = "C0-E003"
    ASSERTION_ID_MISSING = "C0-E004"
    PAIR_DUPLICATE = "C0-E005"
    PAIR_COVERAGE = "C0-E006"
    DENOMINATOR_INVALID = "C0-E007"
    THRESHOLD_NOT_STRICTLY_EXCEEDED = "C0-E008"
    UPPER_BOUND_EXCEEDED = "C0-E008"
    LOWER_BOUND_NOT_STRICTLY_EXCEEDED = "C0-E008"
    AGGREGATE_MISMATCH = "C0-E009"
    GLOBAL_STATUS_MISMATCH = "C0-E010"
    FAMILY_MISMATCH = "C0-E011"
    RESERVE_REASON_INVALID = "C0-E012"
    MISSING_OR_NONFINITE_BOUND = "C0-E013"
    REFERENCE_THRESHOLD_MISMATCH = "C0-E014"
    EVIDENCE_MISSING = "C0-E015"
    NONFINITE_VALUE = "C0-E016"
    NEGATIVE_MEASURE = "C0-E017"
    CLOSURE_KEYS_INVALID = "C0-E018"


@dataclass(frozen=True)
class ValidationErrorItem:
    code: str
    layer: str
    path: str
    message: str


@dataclass
class ValidationReport:
    schema_issues: list[ValidationErrorItem] = field(default_factory=list)
    contract_issues: list[ValidationErrorItem] = field(default_factory=list)
    business_issues: list[ValidationErrorItem] = field(default_factory=list)

    @property
    def all_issues(self) -> list[ValidationErrorItem]:
        return [*self.schema_issues, *self.contract_issues, *self.business_issues]

    @property
    def codes(self) -> list[str]:
        return [item.code for item in self.all_issues]

    @property
    def is_valid(self) -> bool:
        return not self.all_issues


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
    p = Path(path) if isinstance(path, str) else path
    data = load_json_strict(p)
    if not isinstance(data, dict):
        raise ValueError("Archive report must be a JSON object.")
    return data


def load_schema_v2_1(path: Path = SCHEMA_PATH) -> dict[str, Any]:
    data = load_json_strict(path)
    if not isinstance(data, dict):
        raise ValueError("Schema must be a JSON object.")
    return data


def check_draft07_schema(schema: dict[str, Any]) -> None:
    if not isinstance(schema, dict):
        raise jsonschema.SchemaError("Schema must be a JSON object.")
    declared = schema.get("$schema")
    if declared != DRAFT07_SCHEMA_URI:
        raise jsonschema.SchemaError(
            f"Unsupported $schema: expected {DRAFT07_SCHEMA_URI!r}, got {declared!r}."
        )
    Draft7Validator.check_schema(schema)


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    return False


def validate_c0_report(
    report: dict[str, Any],
    schema: dict[str, Any] | None = None,
    tol: float = 1e-12,
) -> ValidationReport:
    if not _is_finite_number(tol) or tol < 0:
        raise ValueError("tol must be a finite non-negative number.")

    active_schema = schema if schema is not None else load_schema_v2_1()
    check_draft07_schema(active_schema)

    schema_issues: list[ValidationErrorItem] = []
    contract_issues: list[ValidationErrorItem] = []
    business_issues: list[ValidationErrorItem] = []

    if not isinstance(report, dict):
        schema_issues.append(
            ValidationErrorItem(C0ErrorCode.SCHEMA_INVALID, "structural", "$", "Archive must be an object.")
        )
        return ValidationReport(schema_issues, contract_issues, business_issues)

    # 1. Structural Layer (JSON Schema Draft-07)
    validator = Draft7Validator(active_schema)
    for err in validator.iter_errors(report):
        path = "$." + ".".join(str(p) for p in err.absolute_path) if err.absolute_path else "$"
        schema_issues.append(
            ValidationErrorItem(C0ErrorCode.SCHEMA_INVALID, "structural", path, err.message)
        )

    if schema_issues:
        return ValidationReport(schema_issues, contract_issues, business_issues)

    meta = report["meta"]
    assertions = report["assertions"]
    cloture = report.get("cloture_d6", {})
    conventions = meta["conventions_audit"]
    profil = conventions["profil_validation"]
    tau_den = conventions["tau_den_min"]
    orientations = set(meta.get("orientations", []))
    seeds = set(meta.get("graines", []))

    if profil == "reference_v2_1":
        if orientations != EXPECTED_ORIENTATIONS:
            business_issues.append(
                ValidationErrorItem(
                    C0ErrorCode.PAIR_COVERAGE, "business", "$.meta.orientations", "Reference orientations mismatch."
                )
            )
        if seeds != EXPECTED_SEEDS:
            business_issues.append(
                ValidationErrorItem(
                    C0ErrorCode.PAIR_COVERAGE, "business", "$.meta.graines", "Reference seeds mismatch."
                )
            )
        if not math.isclose(tau_den, REFERENCE_TAU_DEN, abs_tol=tol):
            business_issues.append(
                ValidationErrorItem(
                    C0ErrorCode.REFERENCE_THRESHOLD_MISMATCH, "business", "$.meta.conventions_audit.tau_den_min",
                    f"tau_den_min {tau_den} does not match reference value {REFERENCE_TAU_DEN}."
                )
            )

    # Check pentagonal closure keys & non-empty string values (C0-E018)
    if isinstance(cloture, dict):
        missing_keys = CLOSURE_KEYS - set(cloture.keys())
        invalid_val_keys = [
            k for k in CLOSURE_KEYS
            if k in cloture and (not isinstance(cloture[k], str) or not cloture[k].strip())
        ]
        if missing_keys or invalid_val_keys:
            business_issues.append(
                ValidationErrorItem(
                    C0ErrorCode.CLOSURE_KEYS_INVALID, "business", "$.cloture_d6",
                    f"Missing or invalid pentagonal closure keys in cloture_d6: missing={sorted(missing_keys)}, invalid_values={sorted(invalid_val_keys)}"
                )
            )

    expected_pairs = set(itertools.product(orientations, seeds))

    # 2. Contractual Layer
    if len(assertions) != len(EXPECTED_IDS):
        contract_issues.append(
            ValidationErrorItem(
                C0ErrorCode.ASSERTION_COUNT, "contractual", "$.assertions", f"Expected exactly {len(EXPECTED_IDS)} assertions."
            )
        )

    seen_ids: set[str] = set()
    by_id: dict[str, tuple[int, dict[str, Any]]] = {}

    for idx, entry in enumerate(assertions):
        aid = entry.get("id")
        famille = entry.get("famille")
        statut = entry.get("statut")
        motif = entry.get("motif_reserve")
        path = f"$.assertions[{idx}]"

        if aid in seen_ids:
            contract_issues.append(
                ValidationErrorItem(C0ErrorCode.ASSERTION_ID_DUPLICATE, "contractual", f"{path}.id", f"Duplicate ID: {aid}")
            )
        elif aid:
            seen_ids.add(aid)
            by_id[aid] = (idx, entry)

        if aid in EXPECTED_FAMILIES and famille != EXPECTED_FAMILIES[aid]:
            contract_issues.append(
                ValidationErrorItem(
                    C0ErrorCode.FAMILY_MISMATCH, "contractual", f"{path}.famille",
                    f"ID {aid} expects family {EXPECTED_FAMILIES[aid]!r}, got {famille!r}"
                )
            )

        if statut == "RESERVED":
            if not isinstance(motif, str) or not motif.strip():
                contract_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.RESERVE_REASON_INVALID, "contractual", f"{path}.motif_reserve",
                        "RESERVED status requires a non-empty motif_reserve."
                    )
                )
        else:
            if motif is not None:
                contract_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.RESERVE_REASON_INVALID, "contractual", f"{path}.motif_reserve",
                        "motif_reserve must be null when status is not RESERVED."
                    )
                )

    missing_ids = EXPECTED_IDS - seen_ids
    for m_id in sorted(missing_ids):
        contract_issues.append(
            ValidationErrorItem(C0ErrorCode.ASSERTION_ID_MISSING, "contractual", "$.assertions", f"Missing ID: {m_id}")
        )

    # 3. Business Layer
    for idx, entry in enumerate(assertions):
        aid = entry.get("id", "")
        status = entry.get("statut")
        path = f"$.assertions[{idx}]"
        val = entry.get("valeur_mesuree")
        seuil = entry.get("seuil_reference")

        # Threshold reference check under reference_v2_1 profile
        if profil == "reference_v2_1" and aid in EXPECTED_THRESHOLDS and seuil is not None:
            if _is_finite_number(seuil) and not math.isclose(seuil, EXPECTED_THRESHOLDS[aid], abs_tol=tol):
                business_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.REFERENCE_THRESHOLD_MISMATCH, "business", f"{path}.seuil_reference",
                        f"Threshold for {aid} ({seuil}) does not match reference value ({EXPECTED_THRESHOLDS[aid]})."
                    )
                )

        # Check T-* and G-* assertions upper bounds and finiteness
        if aid.startswith(("T-", "G-")) and status == "PASS":
            if not _is_finite_number(val) or not _is_finite_number(seuil):
                business_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.MISSING_OR_NONFINITE_BOUND, "business", f"{path}.valeur_mesuree",
                        f"{aid} PASS assertion requires finite measurement and threshold."
                    )
                )
            elif val > seuil + tol:
                business_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.UPPER_BOUND_EXCEEDED, "business", f"{path}.valeur_mesuree",
                        f"{aid} measurement {val} exceeds threshold {seuil}."
                    )
                )

    # F-01 validation
    if "F-01" in by_id:
        idx, f01 = by_id["F-01"]
        path = f"$.assertions[{idx}]"
        obs1 = f01.get("observations_f01")
        val1 = f01.get("valeur_mesuree")
        seuil1 = f01.get("seuil_reference")

        if obs1 is None or not isinstance(obs1, list) or len(obs1) == 0:
            business_issues.append(
                ValidationErrorItem(C0ErrorCode.EVIDENCE_MISSING, "business", f"{path}.observations_f01", "Missing observations for F-01.")
            )
        else:
            pairs1 = [(o.get("orientation"), o.get("graine")) for o in obs1]
            if len(pairs1) != len(set(pairs1)):
                business_issues.append(
                    ValidationErrorItem(C0ErrorCode.PAIR_DUPLICATE, "business", f"{path}.observations_f01", "Duplicate (orientation, graine) pair in F-01.")
                )
            if set(pairs1) != expected_pairs:
                business_issues.append(
                    ValidationErrorItem(C0ErrorCode.PAIR_COVERAGE, "business", f"{path}.observations_f01", "Incomplete coverage of (orientation, graine) in F-01.")
                )
            
            rho_vals = [o.get("rho_0") for o in obs1 if _is_finite_number(o.get("rho_0"))]
            if rho_vals and val1 is not None and _is_finite_number(val1):
                if not math.isclose(val1, min(rho_vals), abs_tol=tol):
                    business_issues.append(
                        ValidationErrorItem(C0ErrorCode.AGGREGATE_MISMATCH, "business", f"{path}.valeur_mesuree", "F-01 measured value mismatch vs min(rho_0).")
                    )
            
            if f01.get("statut") == "PASS" and _is_finite_number(seuil1) and rho_vals:
                if min(rho_vals) <= seuil1:
                    business_issues.append(
                        ValidationErrorItem(C0ErrorCode.LOWER_BOUND_NOT_STRICTLY_EXCEEDED, "business", f"{path}.statut", "min(rho_0) must strictly exceed lower bound threshold for F-01 PASS.")
                    )

    # F-02 validation
    if "F-02" in by_id:
        idx, f02 = by_id["F-02"]
        path = f"$.assertions[{idx}]"
        obs2 = f02.get("observations_f02")
        metrics = f02.get("metriques_f02", {})

        if obs2 is None or not isinstance(obs2, list) or len(obs2) == 0:
            business_issues.append(
                ValidationErrorItem(C0ErrorCode.EVIDENCE_MISSING, "business", f"{path}.observations_f02", "Missing observations for F-02.")
            )
        else:
            pairs2 = [(o.get("orientation"), o.get("graine")) for o in obs2]
            if len(pairs2) != len(set(pairs2)):
                business_issues.append(
                    ValidationErrorItem(C0ErrorCode.PAIR_DUPLICATE, "business", f"{path}.observations_f02", "Duplicate (orientation, graine) pair in F-02.")
                )
            if set(pairs2) != expected_pairs:
                business_issues.append(
                    ValidationErrorItem(C0ErrorCode.PAIR_COVERAGE, "business", f"{path}.observations_f02", "Incomplete coverage of (orientation, graine) in F-02.")
                )

            for o_idx, o in enumerate(obs2):
                den = o.get("norme_den_J0a_v1")
                if _is_finite_number(den) and den <= tau_den:
                    business_issues.append(
                        ValidationErrorItem(
                            C0ErrorCode.DENOMINATOR_INVALID, "business", f"{path}.observations_f02[{o_idx}].norme_den_J0a_v1",
                            f"Denominator {den} <= tau_den_min ({tau_den})."
                        )
                    )

            if isinstance(metrics, dict):
                m_den = metrics.get("norme_den_J0a_v1")
                if _is_finite_number(m_den) and m_den <= tau_den:
                    business_issues.append(
                        ValidationErrorItem(
                            C0ErrorCode.DENOMINATOR_INVALID, "business", f"{path}.metriques_f02.norme_den_J0a_v1",
                            f"Metrics denominator {m_den} <= tau_den_min ({tau_den})."
                        )
                    )
                
                chi_vals = [o.get("chi_1") for o in obs2 if _is_finite_number(o.get("chi_1"))]
                if chi_vals and _is_finite_number(metrics.get("chi_1")):
                    if not math.isclose(metrics["chi_1"], min(chi_vals), abs_tol=tol):
                        business_issues.append(
                            ValidationErrorItem(
                                C0ErrorCode.AGGREGATE_MISMATCH, "business", f"{path}.metriques_f02.chi_1",
                                "Metrics chi_1 mismatch vs min(chi_1) of observations."
                            )
                        )

            val_f02 = f02.get("valeur_mesuree")
            if isinstance(metrics, dict) and _is_finite_number(val_f02) and _is_finite_number(metrics.get("chi_1")):
                if not math.isclose(val_f02, metrics["chi_1"], abs_tol=tol):
                    business_issues.append(
                        ValidationErrorItem(
                            C0ErrorCode.AGGREGATE_MISMATCH, "business", f"{path}.valeur_mesuree",
                            "F-02 valeur_mesuree does not match metriques_f02.chi_1."
                        )
                    )

            seuil2 = f02.get("seuil_reference")
            if f02.get("statut") == "PASS" and _is_finite_number(seuil2) and isinstance(metrics, dict) and _is_finite_number(metrics.get("chi_1")):
                if metrics["chi_1"] <= seuil2:
                    business_issues.append(
                        ValidationErrorItem(
                            C0ErrorCode.LOWER_BOUND_NOT_STRICTLY_EXCEEDED, "business", f"{path}.statut",
                            "chi_1 must strictly exceed lower bound threshold for F-02 PASS."
                        )
                    )

    # F-03 validation (Réouverture métrologique F-03 / C0-E014 : contrôle du seuil plancher v > s validé par P-19)
    if "F-03" in by_id:
        idx, f03 = by_id["F-03"]
        path = f"$.assertions[{idx}]"
        val3 = f03.get("valeur_mesuree")
        seuil3 = f03.get("seuil_reference")
        status3 = f03.get("statut")

        if status3 == "PASS":
            if not _is_finite_number(val3) or not _is_finite_number(seuil3):
                business_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.MISSING_OR_NONFINITE_BOUND, "business", f"{path}.valeur_mesuree",
                        "F-03 PASS assertion requires finite measurement and threshold."
                    )
                )
            elif val3 <= seuil3 + tol:
                business_issues.append(
                    ValidationErrorItem(
                        C0ErrorCode.LOWER_BOUND_NOT_STRICTLY_EXCEEDED, "business", f"{path}.statut",
                        f"F-03 measurement {val3} must strictly exceed lower bound threshold {seuil3}."
                    )
                )

    # Global status precedence rule check: FAIL > RESERVED > PASS
    statuses = [a.get("statut") for a in assertions if isinstance(a, dict)]
    global_status = meta.get("statut_global")

    if "FAIL" in statuses:
        expected_global = "FAIL"
    elif "RESERVED" in statuses:
        expected_global = "RESERVED"
    else:
        expected_global = "PASS"

    if global_status != expected_global:
        business_issues.append(
            ValidationErrorItem(
                C0ErrorCode.GLOBAL_STATUS_MISMATCH, "business", "$.meta.statut_global",
                f"Global status is {global_status!r}, but assertions require {expected_global!r}."
            )
        )

    return ValidationReport(schema_issues, contract_issues, business_issues)
