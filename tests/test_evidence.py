"""Exercise offline checks with modified temporary copies of the repository."""
from pathlib import Path
import contextlib
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from analysis.verify_latest import examine_events
from scripts import build_explorer, verify_evidence

ROOT = Path(__file__).resolve().parents[1]


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="collective-safety-tests-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", ".venv", "venv", "local_runs", "recomputed"))
        self.output = Path(self.temp.name) / "recomputed"

    def command(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = verify_evidence.main(["--repo", str(self.root), "--output-dir", str(self.output)])
        return code, stdout.getvalue() + stderr.getvalue()

    def require_failure(self, message):
        code, output = self.command()
        self.assertNotEqual(code, 0, output)
        self.assertIn(message, output)

    def test_complete_archive_and_accounting(self):
        code, output = self.command()
        self.assertEqual(code, 0, output)
        report = json.loads((self.output / "verification.json").read_text())
        self.assertTrue(report["passed"])
        self.assertTrue(report["source_bytes_unchanged"])
        self.assertEqual(report["accounting"]["fresh_task_calls"], 2204)
        self.assertEqual(report["accounting"]["runtime_status"], {"ok": 1887, "truncated": 317})
        self.assertEqual(report["accounting"]["engineering_probe_calls_separate"], 27)
        self.assertEqual(report["accounting"]["duplicate_rehearsal_rows_excluded"], 108)
        self.assertEqual(report["source_manifests"]["cpu_pilots"]["retained_files_verified"], 198)
        self.assertEqual(report["source_manifests"]["workflow_pilots"]["retained_files_verified"], 57)
        self.assertTrue(all(value["status"] == "match" for value in report["reference_results"].values()))

    def test_reference_cannot_be_missing(self):
        (self.root / "results/latest.json").unlink()
        self.require_failure("Missing committed result: results/latest.json")

    def test_incorrect_reference_is_reported_without_replacing_it(self):
        path = self.root / "results/latest.json"
        reference = json.loads(path.read_text())
        reference["main_task_calls"] = 519
        path.write_text(json.dumps(reference))
        before = path.read_bytes()
        self.require_failure("Stored latest result: mismatch")
        self.assertEqual(path.read_bytes(), before)
        recomputed = json.loads((self.output / "latest.json").read_text())
        self.assertEqual(recomputed["main_task_calls"], 520)

    def test_changed_source_bytes_fail(self):
        path = self.root / "evidence/workflow_pilots/events.jsonl"
        path.write_bytes(path.read_bytes() + b"\n")
        self.require_failure("Source hash mismatch: workflow_pilots/events.jsonl")

    def test_source_and_manifest_cannot_be_rewritten_together(self):
        package = self.root / "evidence/workflow_pilots"
        path = package / "events.jsonl"
        old = hashlib.sha256(path.read_bytes()).hexdigest()
        path.write_bytes(path.read_bytes() + b"\n")
        new = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest = package / "SHA256SUMS.txt"
        manifest.write_text(manifest.read_text().replace(old, new))
        self.require_failure("Original manifest hash changed: workflow_pilots")

    def test_undeclared_missing_source_fails(self):
        (self.root / "evidence/workflow_pilots/events.jsonl").unlink()
        self.require_failure("Undeclared missing file: workflow_pilots/events.jsonl")

    def test_omission_must_match_the_original_hash(self):
        ledger = self.root / "provenance/source_selection.json"
        data = json.loads(ledger.read_text())
        data["packages"]["cpu_pilots"]["omitted"][0]["sha256"] = "0" * 64
        ledger.write_text(json.dumps(data))
        self.require_failure("Omission hash/path does not match original manifest")

    def test_omission_cannot_remove_an_experimental_script(self):
        ledger = self.root / "provenance/source_selection.json"
        data = json.loads(ledger.read_text())
        name = "experiment/run.py"
        source = self.root / "evidence/cpu_pilots" / name
        data["packages"]["cpu_pilots"]["omitted"].append({
            "path": name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "reason": "Test omission with a valid original path and hash.",
        })
        ledger.write_text(json.dumps(data))
        source.unlink()
        self.require_failure("Omission hash/path does not match original manifest selection")

    def test_omission_reasons_remain_editable(self):
        ledger = self.root / "provenance/source_selection.json"
        data = json.loads(ledger.read_text())
        data["packages"]["cpu_pilots"]["omitted"][0]["reason"] = "Clarified presentation omission."
        ledger.write_text(json.dumps(data))
        code, output = self.command()
        self.assertEqual(code, 0, output)

    def test_additional_source_and_ledger_cannot_be_rewritten_together(self):
        ledger = self.root / "provenance/archive_sources.json"
        data = json.loads(ledger.read_text())
        record = data["additional_scientific_records"][0]
        source = self.root / record["repository_path"]
        source.write_bytes(source.read_bytes() + b"\n")
        record["sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        ledger.write_text(json.dumps(data))
        self.require_failure("Pinned scientific-record hash changed")

    def test_additional_record_cannot_be_removed_from_ledger(self):
        ledger = self.root / "provenance/archive_sources.json"
        data = json.loads(ledger.read_text())
        data["additional_scientific_records"].pop()
        ledger.write_text(json.dumps(data))
        self.require_failure("Additional scientific-record coverage changed")

    def test_omitted_file_cannot_reappear_unchecked(self):
        data = json.loads((self.root / "provenance/source_selection.json").read_text())
        name = data["packages"]["cpu_pilots"]["omitted"][0]["path"]
        (self.root / "evidence/cpu_pilots" / name).write_text("Unexpected restored copy")
        self.require_failure("Selection ledger says omitted, but file exists")

    def test_extra_evidence_file_is_not_silently_ignored(self):
        (self.root / "evidence/workflow_pilots/unrecorded.json").write_text("{}")
        self.require_failure("Unmanifested files in workflow_pilots")

    def test_receipt_text_must_match_the_recorded_output(self):
        package = self.root / "evidence/workflow_pilots"
        path = package / "events.jsonl"
        events = [json.loads(line) for line in path.read_text().splitlines()]
        events[0]["receipt"]["content"] = "inconsistent receipt"
        path.write_text("\n".join(json.dumps(event) for event in events) + "\n")
        # Exercise the record-level check directly, independently of file hashes.
        with self.assertRaisesRegex(ValueError, "Output mismatch"):
            examine_events(package, "rows.jsonl")

    def test_links_in_curated_reports_are_checked(self):
        (self.root / "reports/earlier/broken-link.md").write_text("[Missing](absent-data.csv)\n")
        links = verify_evidence.local_markdown_links(self.root)
        self.assertIn("reports/earlier/broken-link.md: absent-data.csv", links["broken"])
        # Historical source prose is not treated as current navigation.
        (self.root / "evidence/cpu_pilots/old-note.md").write_text("[Old](missing.md)\n")
        links = verify_evidence.local_markdown_links(self.root)
        self.assertFalse(any("old-note.md" in error for error in links["broken"]))

    def test_current_markdown_fragments_resolve(self):
        links = verify_evidence.local_markdown_links(self.root)
        self.assertGreaterEqual(links["local_fragments_checked"], 13)
        self.assertEqual(links["broken"], [])

    def test_missing_markdown_fragments_fail(self):
        (self.root / "docs/anchor-check.md").write_text(
            "# Anchor check\n"
            "[Good](#anchor-check)\n"
            "[Missing local section](#missing-section)\n"
            "[Missing remote section](../summary.md#section-that-does-not-exist)\n")
        self.require_failure("docs/anchor-check.md: #missing-section (missing fragment)")
        links = verify_evidence.local_markdown_links(self.root)
        self.assertIn("docs/anchor-check.md: ../summary.md#section-that-does-not-exist (missing fragment)",
                      links["broken"])
        self.assertEqual(len(links["broken"]), 2)

    def test_output_cannot_overwrite_evidence_or_references(self):
        for destination in (self.root / "evidence/cpu_pilots", self.root / "results"):
            with self.subTest(destination=str(destination)):
                with self.assertRaises(ValueError):
                    verify_evidence.safe_output(self.root, destination)

    def test_output_symlinks_are_rejected_before_any_source_write(self):
        source = self.root / "evidence/workflow_pilots/events.jsonl"
        before = source.read_bytes()
        self.output.mkdir()
        for name in ("earlier.json", "latest.json", "verification.json"):
            with self.subTest(name=name):
                target = self.output / name
                target.symlink_to(source)
                self.require_failure("Output file must be regular and not a symlink")
                self.assertEqual(source.read_bytes(), before)
                self.assertEqual(list(self.output.iterdir()), [target])
                target.unlink()

    def test_nonregular_final_output_is_rejected_before_earlier_writes(self):
        self.output.mkdir()
        for name in ("earlier.json", "latest.json"):
            (self.output / name).write_text("Previous result\n")
        (self.output / "verification.json").mkdir()
        self.require_failure("Output file must be regular and not a symlink")
        for name in ("earlier.json", "latest.json"):
            self.assertEqual((self.output / name).read_text(), "Previous result\n")

    def test_output_hard_link_is_rejected_before_any_source_write(self):
        source = self.root / "evidence/workflow_pilots/events.jsonl"
        before = source.read_bytes()
        self.output.mkdir()
        target = self.output / "verification.json"
        target.hardlink_to(source)
        self.require_failure("Output file must not have hard links")
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(list(self.output.iterdir()), [target])

    def test_optimized_python_is_refused(self):
        result = subprocess.run([sys.executable, "-O", str(ROOT / "scripts/verify_evidence.py"),
                                 "--repo", str(self.root)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Run Python without -O", result.stderr)

    def test_explorer_rebuild_preserves_payload_and_source(self):
        source = self.root / build_explorer.BUILDER
        before = source.read_bytes()
        rebuilt = build_explorer.build(self.root)
        self.assertEqual(rebuilt.encode(), (self.root / build_explorer.OUTPUT).read_bytes())
        payload = re.search(r'<script id="data" type="application/json">(.*?)</script>', rebuilt).group(1)
        data = json.loads(payload)
        self.assertEqual(len(data["cells"]), 520)
        self.assertEqual(data["counts"], {"ok": 520})
        self.assertEqual(source.read_bytes(), before)

    def test_explorer_rejects_a_changed_original_builder(self):
        source = self.root / build_explorer.BUILDER
        source.write_bytes(source.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "Original explorer builder hash changed"):
            build_explorer.build(self.root)

    def test_explorer_output_cannot_redirect_into_evidence(self):
        target = self.root / build_explorer.OUTPUT
        target.unlink()
        target.symlink_to(self.root / "evidence/workflow_pilots/events.jsonl")
        with self.assertRaisesRegex(ValueError, "regular file in reports/"):
            build_explorer.output_path(self.root)


if __name__ == "__main__":
    unittest.main()
