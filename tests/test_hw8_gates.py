"""Regression checks for the live HW8 design gate."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"
REFERENCE_RUN = RUNS / "hw8-v2-live-01"


class DesignGateArithmeticTests(unittest.TestCase):
    def run_gate(self, replacements: tuple[tuple[str, str], ...] = ()) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory(prefix="gate-test-", dir=RUNS) as temporary:
            run = Path(temporary)
            for name in ("requirements_review.md", "jira_tasks.md", "test_model.md"):
                shutil.copy2(REFERENCE_RUN / name, run / name)

            old_ref = "artifacts/runs/hw8-v2-live-01/requirements_review.md"
            new_ref = str((run / "requirements_review.md").relative_to(ROOT))
            for name in ("jira_tasks.md", "test_model.md"):
                path = run / name
                text = path.read_text(encoding="utf-8")
                self.assertIn(old_ref, text)
                path.write_text(text.replace(old_ref, new_ref), encoding="utf-8")

            model_path = run / "test_model.md"
            model = model_path.read_text(encoding="utf-8")
            for old, new in replacements:
                self.assertIn(old, model)
                model = model.replace(old, new, 1)
            model_path.write_text(model, encoding="utf-8")

            return subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "check_design_gate.py"),
                 "input/requirements_v2.md", str(run.relative_to(ROOT))],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )

    def test_valid_run_passes(self) -> None:
        result = self.run_gate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_wrong_formula_and_award_are_rejected(self) -> None:
        result = self.run_gate((
            ("min(4×5, 30)=20", "min(4×5, 30)=19"),
            ("Начислено 20 баллов по настройкам", "Начислено 19 баллов по настройкам"),
        ))
        self.assertEqual(result.returncode, 2)
        self.assertIn("TC-18: wrong min(N×P, L) result", result.stdout + result.stderr)

    def test_award_must_match_formula(self) -> None:
        result = self.run_gate(((
            "Начислено 20 баллов по настройкам", "Начислено 19 баллов по настройкам",
        ),))
        self.assertEqual(result.returncode, 2)
        self.assertIn("TC-18: awarded amount differs", result.stdout + result.stderr)

    def test_formula_inputs_must_match_data(self) -> None:
        result = self.run_gate(((
            "N=4, P=5, L=30", "N=4, P=6, L=30",
        ),))
        self.assertEqual(result.returncode, 2)
        self.assertIn("TC-18: formula inputs differ", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
