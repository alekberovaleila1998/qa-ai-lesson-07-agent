#!/usr/bin/env python3
"""Check a saved run review against its source and print the actual gate."""

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"
INPUT = ROOT / "input"
REQ = re.compile(r"REQ-\d{2}")
GATE = re.compile(r"(?:Статус|Gate Result|Review Gate)\s*:\s*\**(PASS|BLOCKED)\b", re.I)


def fail(message: str) -> None:
    print(f"INVALID: {message}", file=sys.stderr)
    raise SystemExit(2)


if len(sys.argv) != 3:
    fail("usage: check_review_gate.py input/requirements_vN.md artifacts/runs/<run-id>/requirements_review.md")

source = (ROOT / sys.argv[1]).resolve()
review_path = (ROOT / sys.argv[2]).resolve()
if INPUT not in source.parents or RUNS not in review_path.parents:
    fail("paths must stay in input/ and artifacts/runs/")
if source.name not in {"requirements_v1.md", "requirements_v2.md"}:
    fail("unknown source version")
if review_path.name != "requirements_review.md" or not source.is_file() or not review_path.is_file():
    fail("source or review file missing")

source_text = source.read_text(encoding="utf-8")
review_text = review_path.read_text(encoding="utf-8")
if "стр." in review_text.lower():
    fail("local Markdown references must say 'строка N', not 'стр. N'")
source_ids = set(REQ.findall(source_text))
reviewed_ids = {REQ.search(line).group() for line in review_text.splitlines()
                if re.match(r"^\|\s*REQ-\d{2}\s*\|", line)}
if not source_ids or reviewed_ids != source_ids:
    fail(f"reviewed REQ differ from source: missing={sorted(source_ids - reviewed_ids)}")
if str(source.relative_to(ROOT)) not in review_text:
    fail("review does not name the exact source")

gates = {match.group(1).upper() for match in GATE.finditer(review_text)}
if len(gates) != 1:
    fail(f"expected one unambiguous PASS/BLOCKED gate, got {sorted(gates)}")
gate = gates.pop()
if (source.name == "requirements_v1.md" and
        "не определены способ подтверждения контрольной точки" in source_text.lower() and
        gate != "BLOCKED"):
    fail("v1 source explicitly lacks the checkpoint confirmation action needed for the core completion flow")
if source.name == "requirements_v2.md":
    lower_review = review_text.lower()
    if not ("после входа" in lower_review and
            ("автомат" in lower_review or "повторн" in lower_review)):
        fail("v2 review omitted the open question about automatic start versus a repeated action after guest login")
finding_section = re.search(r"(?s)##\s*3\.\s*(?:Таблица находок|Findings Table)(.*?)(?:\n##\s*4\.)",
                            review_text, re.I)
if finding_section:
    blocking_row = False
    for line in finding_section.group(1).splitlines():
        if not re.match(r"^\|\s*F-\d+", line):
            continue
        row = [part.strip().strip("*") for part in line.strip("|").split("|")]
        if len(row) >= 3 and (re.match(r"Блокирующ|Blocking", row[2], re.I) or
                              re.match(r"Блокирующ|Blocking", row[-1], re.I)):
            blocking_row = True
    if blocking_row and gate != "BLOCKED":
        fail("blocking finding conflicts with PASS gate")

print(gate)
