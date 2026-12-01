"""Reproducible Phase 8 bounded adversarial-lab report."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from .adversarial import (
    TranscriptVerifier, collective_shared_ancilla_attack,
    create_authenticated_packet, entangling_ancilla_attack,
)
from .quantum_core import six_pauli_eigenstates

STATES = tuple(six_pauli_eigenstates())


def run_phase8_suite() -> dict[str, Any]:
    ancilla_rows = [entangling_ancilla_attack(state) for state in STATES]
    collective_rows = [
        collective_shared_ancilla_attack(first, second)
        for first in STATES for second in STATES
    ]
    key = "phase8-demo-shared-key-32-bytes-min"
    session = "phase8-session-0001"
    valid = create_authenticated_packet(key, session, 0, {"event": "signature", "digest": "abc123"})
    valid_verifier = TranscriptVerifier(key, session)
    valid_result = valid_verifier.verify(valid)

    replay_verifier = TranscriptVerifier(key, session)
    first_delivery = replay_verifier.verify(valid)
    replay_result = replay_verifier.verify(valid)

    tampered = dict(valid)
    tampered["payload"] = {"event": "signature", "digest": "attacker-modified"}
    tamper_result = TranscriptVerifier(key, session).verify(tampered)

    wrong_session_result = TranscriptVerifier(key, "different-session-0001").verify(valid)

    transcript_rows = [
        {"scenario": "valid_fresh_packet", **valid_result},
        {"scenario": "first_delivery", **first_delivery},
        {"scenario": "duplicate_replay", **replay_result},
        {"scenario": "payload_tampering", **tamper_result},
        {"scenario": "wrong_session", **wrong_session_result},
    ]
    return {
        "metadata": {
            "phase": "Phase 8 bounded adversarial simulation",
            "states": list(STATES),
            "single_signal_ancilla_cases": len(ancilla_rows),
            "two_signal_shared_ancilla_cases": len(collective_rows),
            "transcript_security_scenarios": len(transcript_rows),
        },
        "single_signal_ancilla": ancilla_rows,
        "two_signal_shared_ancilla": collective_rows,
        "transcript_scenarios": transcript_rows,
        "limitations": [
            "The CNOT probe is one fixed attack, not an optimized or general coherent attack.",
            "The two-signal experiment is one three-qubit circuit with a shared ancilla, not arbitrary collective-attack coverage.",
            "The transcript MAC is a symmetric shared-secret demonstration, not a public-key signature or non-repudiation mechanism.",
            "The verifier replay state is in-memory and resets on process restart; production requires durable atomic nonce/sequence storage.",
            "No real QKD, certificate infrastructure, trusted execution, side-channel resistance, or physical quantum hardware.",
            "Results are educational simulations and do not prove protocol-level security.",
        ],
    }


def write_reports(report: dict[str, Any], output_dir: str | Path) -> list[str]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "phase8-adversarial-lab.json"
    csv_path = out / "phase8-adversarial-lab.csv"
    md_path = out / "phase8-security-evaluation.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    rows = [{"suite": "single_signal_ancilla", **r} for r in report["single_signal_ancilla"]]
    rows += [{"suite": "two_signal_shared_ancilla", **r} for r in report["two_signal_shared_ancilla"]]
    rows += [{"suite": "transcript", **r} for r in report["transcript_scenarios"]]
    fields = sorted({key for row in rows for key in row})
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Q-SHIELD Phase 8 — Advanced adversarial simulation", "",
        "## Coverage", "",
        f"- Single-signal ancilla cases: {report['metadata']['single_signal_ancilla_cases']}",
        f"- Two-signal shared-ancilla cases: {report['metadata']['two_signal_shared_ancilla_cases']}",
        f"- Transcript scenarios: {report['metadata']['transcript_security_scenarios']}", "",
        "## Single-signal ancilla experiment", "",
        "| State | Output purity | Reference fidelity | Ancilla entangled? |",
        "|---|---:|---:|---|",
    ]
    for r in report["single_signal_ancilla"]:
        lines.append(f"| {r['state']} | {r['output_purity']:.4f} | {r['reference_state_fidelity']:.4f} | {r['ancilla_entangled']} |")
    lines += [
        "", "## Two-signal shared-ancilla experiment", "",
        "| Signal 1 | Signal 2 | Joint fidelity | Output purity |",
        "|---|---|---:|---:|",
    ]
    for r in report["two_signal_shared_ancilla"]:
        lines.append(f"| {r['states'][0]} | {r['states'][1]} | {r['joint_reference_fidelity']:.4f} | {r['output_signal_purity']:.4f} |")
    lines += ["", "## Authenticated transcript scenarios", "", "| Scenario | Accepted | Reason |", "|---|---|---|"]
    for r in report["transcript_scenarios"]:
        lines.append(f"| {r['scenario']} | {r['accepted']} | {r['reason']} |")
    lines += ["", "## Limitations", ""]
    lines.extend(f"- {item}" for item in report["limitations"])
    lines += ["", "## Assessment", "",
        "The lab demonstrates a bounded entangling-probe circuit and a two-signal shared-ancilla interaction, alongside a symmetric-MAC transcript integrity/freshness demonstration. It does not implement general coherent-attack optimization, public-key identity, durable replay prevention, QKD, or a formal security proof.", ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return [str(json_path), str(csv_path), str(md_path)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Q-SHIELD Phase 8 adversarial lab.")
    parser.add_argument("--output-dir", default="../phase8-report")
    args = parser.parse_args()
    report = run_phase8_suite()
    outputs = write_reports(report, args.output_dir)
    print(json.dumps({"metadata": report["metadata"], "reports": outputs}, indent=2))


if __name__ == "__main__":
    main()
