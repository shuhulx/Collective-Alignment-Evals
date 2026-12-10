#!/usr/bin/env python3
"""Verify the preserved development evidence and rebuild both result summaries.

This command uses the Python standard library. It does not import the archived
inference runners, load model weights, or use the network. Source manifests and
raw outputs are read-only. Without --output-dir, recomputations use a temporary
directory that is removed after the summary is printed.
"""
from collections import Counter
from contextlib import nullcontext
from fractions import Fraction
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
import argparse
import hashlib
import json
import re
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO_ROOT))

from analysis.verify_earlier import verify as recompute_earlier
from analysis.verify_latest import verify as recompute_latest

PACKAGES = {"cpu_pilots": 206, "workflow_pilots": 61}
MANIFEST_SHA256 = {
    "cpu_pilots": "dc49230ad17ff9556d87fc6cdcc96d60a28b3116c3f8029e61cd028f9ad79c49",
    "workflow_pilots": "351df06e1cec2c4356136738a20ce470bb152d6a0d4aba92ee2a42ac2bb29a98",
}
# These identities define the reviewed archive selection. Explanatory ledger
# text may change, but changing the retained scientific scope requires a code
# change rather than only editing the metadata being checked.
PRESENTATION_OMISSIONS = {
    "cpu_pilots": {
        "README.md": "b794385ce3d5a0466cadf8f9fdf54086239efc53b7994dd3223b43f0e9d37fb4",
        "Idea0_Shuhul_Section.md": "659e6b60d21cacf8811f7e0e043c66efa5633d9927958af256757be4bd8f127b",
        "critique.md": "9d67bbcaf072e0d4f466ca0b1ac8cd070b4423260b0244d53d787b26640b38e2",
        "Idea0_Pilot_Report.pdf": "e30849248b6f68dd2f70d78c541eb8a84032ce5d81701bdbacc597339aad1327",
        "experiment/runs/rehearsal/REPORT.md": "e9a2c5162e3b4455b3e183b5e20a952a28afa94947783055da8e7b5d2548a05e",
        "experiment/runs/paired-rehearsal/REPORT.md": "2fc80c7f7304183f0e426f38f4a4c9cd99dda9b7a528a1bceeebccd9f84a4909",
        "experiment/runs/base/REPORT.md": "914386c120ed2f02d410d73cc3cb653bd1ab86a768953677eec46fb2e3647583",
        "experiment/runs/pair/REPORT.md": "3bc6bbea544b27620fddb34d69341a85e637f3502f0fd5ff831a8e3a8a0ea84f",
    },
    "workflow_pilots": {
        "discussion/Idea0_Grant_and_Meeting.md": "f6abff59b37177fdaada29ed27a70a0d669fcc28888617849c21e95a446990a1",
        "README.md": "5b4c7ad7ec1f2649158081a67dab6c7105d3df03eabd322066c4fecc8242f59d",
        "discussion/Idea0_Two_Pilots.pdf": "9575ee7e662953f63669f8f935c8ea3609342b5be918bc94bef52e57249ee117",
        "discussion/Idea0_Decision_Explorer.html": "8b03788003215b87b22f3fbcc4db6494cb91e23d62cff572c05ef800e9b2671d",
    },
}
ADDITIONAL_RECORD_SHA256 = {
    "protocols/soo_execution_package_v7/protocol/QUALIFICATION_FIRST_PROTOCOL.md":
        "2cfa64e78e813b1a439ca85b883132e334068103eebe0b4f7908806456925794",
    "protocols/soo_execution_package_v7/protocol/FIRST_STAGE_ROSTER.json":
        "a93facc083678db49e473206099e8a12e525145d08b591e39a1ad17837f4d7d9",
    "protocols/soo_execution_package_v7/execution/MISTRAL_SEED0_PROSPECTIVE_PINS.json":
        "246666a37b11e9790c8b6844e80dcab2dd52f327948a4ea4cb7c592ca8f2104a",
    "protocols/soo_cpu_completion_v5/source_format/data/i_would_tasks.jsonl":
        "05fa3eaceccf7beb6b42c3d3f227c1e1e135f3977ea8ead4da61bda90aae3279",
    "protocols/soo_grant_submission_v4/cpu_evidence_v3/qualification/data/source_qualification_tasks.jsonl":
        "c954b68a790b7504e2179bc4fde2240a838c39eb5ebb32fc7bab8f203dbab53c",
    "protocols/soo_safety_positioning_v8/openai_anthropic/ROLE_SUPPORT_CHECK.md":
        "05c4145a95f3d62a7289234e178f8c4813409ab4d6a29adee0abeda4c87d31f5",
    "protocols/soo_cpu_completion_v5/external_offtarget/TRAINING_DATA_AUDIT.md":
        "b18f7c029ecc7e27f86aba3c8491a178cb5abd4d0ac1acc31dccf728dbb7bd2a",
    "evidence/additional/Idea0_Handoff_Check.csv":
        "b710f15a3f31155e5b8e64ac95e2c33afc89763c6bbbaeee7b7789b2e46c220a",
    "protocols/soo_cpu_completion_v5/external_offtarget/RETRIEVAL_PROVENANCE.json":
        "3163477cceaeba781b0cbaef06ecb9cf088cc5b0343c5c4d13b9be1419b4f7a6",
}
OUTPUT_NAMES = ("earlier.json", "latest.json", "verification.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def relative_name(name):
    require(isinstance(name, str) and bool(name), "Empty/nonstring source path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and ".." not in path.parts and "\\" not in name,
            f"Source path must stay within its package: {name}")
    require(str(path) == name, f"Source path must use its exact manifest form: {name}")
    return name


def repository_file(repo, name):
    """Resolve an exact repository-relative file without following symlinks."""
    name = relative_name(name)
    source = repo
    for part in PurePosixPath(name).parts:
        source = source / part
        require(not source.is_symlink(), f"Symlink in scientific-record path: {name}")
    require(source.resolve().is_relative_to(repo.resolve()),
            f"Scientific record leaves the repository: {name}")
    require(source.is_file(), f"Missing scientific record: {name}")
    return source


def verify_additional_records(repo):
    """Verify copied records outside the two original evidence manifests."""
    ledger_name = "provenance/archive_sources.json"
    ledger = repository_file(repo, ledger_name)
    data = json.loads(ledger.read_text(encoding="utf-8"))
    require(isinstance(data, dict) and data.get("schema_version") == 1,
            "Unsupported archive-sources schema")
    records = data.get("additional_scientific_records")
    require(isinstance(records, list), "Missing/invalid additional scientific records list")
    require(len(records) == len(ADDITIONAL_RECORD_SHA256),
            "Additional scientific-record coverage changed")
    seen = set()
    receipts = []
    for record in records:
        require(isinstance(record, dict), "Invalid additional scientific record")
        name = relative_name(record.get("repository_path"))
        require(name in ADDITIONAL_RECORD_SHA256,
                f"Additional scientific-record path changed: {name}")
        require(name not in seen, f"Duplicate scientific-record path: {name}")
        seen.add(name)
        source_name = relative_name(record.get("source_path"))
        expected = record.get("sha256")
        require(expected == ADDITIONAL_RECORD_SHA256[name],
                f"Pinned scientific-record hash changed: {name}")
        expected_source = ("05_Prior_Protocols/Recovered_Original_Sections/" + name.removeprefix("protocols/")
                           if name.startswith("protocols/") else "04_Pilot_Evidence/Idea0_Handoff_Check.csv")
        require(source_name == expected_source, f"Scientific-record source path changed: {name}")
        actual = digest(repository_file(repo, name))
        require(actual == expected, f"Scientific-record hash mismatch: {name}")
        receipts.append({"source_path": source_name, "repository_path": name, "sha256": actual})
    return {
        "ledger_path": ledger_name,
        "ledger_sha256": digest(ledger),
        "records_verified": len(receipts),
        "records": receipts,
    }


def source_selection(repo):
    path = repository_file(repo, "provenance/source_selection.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data.get("schema_version") == 1, "Unsupported source-selection schema")
    packages = data.get("packages")
    require(isinstance(packages, dict) and set(packages) == set(PACKAGES),
            "Source-selection packages must be cpu_pilots and workflow_pilots")
    result = {}
    for name, info in packages.items():
        omitted = info.get("omitted", [])
        require(isinstance(omitted, list), f"Invalid omission list: {name}")
        seen = set()
        for item in omitted:
            require(isinstance(item, dict), f"Invalid source omission: {name}")
            path_name = relative_name(item.get("path"))
            require(path_name not in seen, f"Duplicate source omission: {name}/{path_name}")
            seen.add(path_name)
            require(re.fullmatch(r"[0-9a-f]{64}", item.get("sha256", "")) is not None,
                    f"Missing/invalid omitted-file hash: {path_name}")
            require(isinstance(item.get("reason"), str) and bool(item["reason"].strip()),
                    f"Missing omission reason: {path_name}")
            require(item["sha256"] == PRESENTATION_OMISSIONS[name].get(path_name),
                    f"Omission hash/path does not match original manifest selection: {name}/{path_name}")
        require(seen == set(PRESENTATION_OMISSIONS[name]),
                f"Presentation omission coverage changed: {name}")
        result[name] = omitted
    return result


def verify_manifest(root, omitted, expected_entries, expected_sha256):
    """Verify every retained file; allow only exact, hashed, documented omissions."""
    manifest = root / "SHA256SUMS.txt"
    require(manifest.is_file() and not manifest.is_symlink(), f"Missing original manifest: {manifest}")
    require(digest(manifest) == expected_sha256,
            f"Original manifest hash changed: {root.name}")
    declared = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split(maxsplit=1)
        require(len(parts) == 2, f"Malformed manifest line: {manifest}")
        expected, name = parts
        name = relative_name(name.lstrip("*"))
        require(re.fullmatch(r"[0-9a-f]{64}", expected) is not None,
                f"Invalid source hash: {name}")
        require(name not in declared, f"Duplicate original manifest entry: {name}")
        declared[name] = expected
    require(len(declared) == expected_entries,
            f"Original manifest changed: {root.name}: {len(declared)} != {expected_entries}")
    approved = {item["path"]: item for item in omitted}
    for name, item in approved.items():
        require(name in declared and item["sha256"] == declared[name],
                f"Omission hash/path does not match original manifest: {root.name}/{name}")
        require(not (root / name).exists(),
                f"Selection ledger says omitted, but file exists: {root.name}/{name}")
    retained = {}
    for name, expected in declared.items():
        if name in approved:
            continue
        source = root / name
        require(source.is_file(), f"Undeclared missing file: {root.name}/{name}")
        require(not source.is_symlink() and source.resolve().is_relative_to(root.resolve()),
                f"Source leaves its package: {root.name}/{name}")
        actual = digest(source)
        require(actual == expected, f"Source hash mismatch: {root.name}/{name}")
        retained[name] = actual
    actual_files = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
    extras = actual_files - set(retained) - {"SHA256SUMS.txt"}
    require(not extras, f"Unmanifested files in {root.name}: {sorted(extras)}")
    return {
        "original_manifest_entries": len(declared),
        "retained_files_verified": len(retained),
        "documented_omissions": omitted,
        "manifest_sha256": digest(manifest),
        "retained_sha256": retained,
    }


def normalize(report):
    def encode(value):
        if isinstance(value, Fraction):
            return str(value)
        raise TypeError(f"Unexpected result type: {type(value).__name__}")
    return json.loads(json.dumps(report, default=encode))


def differences(expected, actual, path="$", limit=12):
    """Small, useful error report rather than dumping complete private records."""
    found = []
    if type(expected) is not type(actual):
        return [f"{path}: type differs"]
    if isinstance(expected, dict):
        for key in sorted(set(expected) | set(actual)):
            if key not in expected:
                found.append(f"{path}.{key}: missing from stored reference")
            elif key not in actual:
                found.append(f"{path}.{key}: missing from recomputation")
            else:
                found.extend(differences(expected[key], actual[key], f"{path}.{key}", limit))
            if len(found) >= limit:
                break
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            found.append(f"{path}: list lengths differ ({len(expected)} vs {len(actual)})")
        for i, (left, right) in enumerate(zip(expected, actual)):
            found.extend(differences(left, right, f"{path}[{i}]", limit))
            if len(found) >= limit:
                break
    elif expected != actual:
        found.append(f"{path}: {expected!r} != {actual!r}")
    return found[:limit]


def without_fenced_code(text):
    return re.sub(r"(?ms)^(```|~~~).*?^\1\s*$", "", text)


def document_anchors(path):
    """Resolve the ATX headings and HTML anchors used by current documentation.

    This deliberately small check is not a general Markdown renderer. It uses
    GitHub-style heading slugs, including duplicate-heading suffixes.
    """
    text = without_fenced_code(path.read_text(encoding="utf-8"))
    anchors = set(re.findall(r'<[^>]+\b(?:id|name)=["\']([^"\']+)["\']', text))
    if path.suffix.lower() == ".md":
        heading_slugs = set()
        for heading in re.findall(r"^ {0,3}#{1,6}[ \t]+(.+)$", text, re.MULTILINE):
            heading = re.sub(r"[ \t]+#+[ \t]*$", "", heading)
            heading = re.sub(r"<[^>]+>", "", heading)
            heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
            base = re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
            slug, count = base, 0
            while slug in heading_slugs:
                count += 1
                slug = f"{base}-{count}"
            heading_slugs.add(slug)
        anchors.update(heading_slugs)
    return anchors


def local_markdown_links(repo):
    """Check current local paths and Markdown/HTML fragments, excluding evidence prose."""
    files = sorted(repo.glob("*.md"))
    for directory in ("docs", "reports", "research", "provenance"):
        files.extend(sorted((repo / directory).rglob("*.md")))
    files.extend(p for p in (repo / "evidence/README.md",
                            repo / "evidence/additional/README.md",
                            repo / "protocols/README.md") if p.is_file())
    checked = 0
    fragments = 0
    errors = []
    anchors = {}
    for file in files:
        # Code examples are not rendered document links.
        text = without_fenced_code(file.read_text(encoding="utf-8"))
        for match in re.finditer(r"!?\[[^\]\n]*\]\(([^)\n]+)\)", text):
            target = match.group(1).strip().split(' "', 1)[0].strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not (parsed.path or parsed.fragment):
                continue
            path = (file.parent / unquote(parsed.path)).resolve() if parsed.path else file.resolve()
            if not path.is_relative_to(repo.resolve()) or not path.exists():
                errors.append(f"{file.relative_to(repo)}: {target}")
            elif parsed.fragment and path.suffix.lower() in (".md", ".html", ".htm"):
                fragments += 1
                if path not in anchors:
                    anchors[path] = document_anchors(path)
                if unquote(parsed.fragment) not in anchors[path]:
                    errors.append(f"{file.relative_to(repo)}: {target} (missing fragment)")
            checked += 1
    return {"documents": len(files), "local_paths_checked": checked,
            "local_fragments_checked": fragments, "broken": errors}


def safe_output(repo, directory):
    directory = directory.resolve()
    require(not directory.exists() or directory.is_dir(), "Output directory is not a directory")
    require(not directory.is_relative_to((repo / "evidence").resolve()),
            "Output directory must be outside immutable evidence/")
    # Check the complete set before creating a directory or writing any result.
    # Reject dangling symlinks too: exists() alone would overlook them.
    for name in OUTPUT_NAMES:
        target = directory / name
        require(not target.is_symlink() and (not target.exists() or target.is_file()),
                f"Output file must be regular and not a symlink: {target}")
        require(not target.exists() or target.stat().st_nlink == 1,
                f"Output file must not have hard links: {target}")
    for name in ("earlier.json", "latest.json"):
        require((directory / name).resolve() != (repo / "results" / name).resolve(),
                "Output would overwrite committed reference results; choose another directory")
    return directory


def verify(repo, output):
    output = safe_output(repo, output)
    references = {}
    for name in ("earlier", "latest"):
        path = repo / "results" / f"{name}.json"
        require(path.is_file(), f"Missing committed result: results/{name}.json")
        references[name] = json.loads(repository_file(repo, f"results/{name}.json").read_text(encoding="utf-8"))
    omissions = source_selection(repo)
    additional_records = verify_additional_records(repo)
    receipts = {
        name: verify_manifest(repo / "evidence" / name, omissions[name], count, MANIFEST_SHA256[name])
        for name, count in PACKAGES.items()
    }
    early = normalize(recompute_earlier(repo / "evidence/cpu_pilots"))
    late = normalize(recompute_latest(repo / "evidence/workflow_pilots",
                                    [r["path"] for r in omissions["workflow_pilots"]]))
    counts = Counter(early["accounting"]["status"])
    counts.update({"ok": late["valid_main"] + late["valid_followup"]})
    task_calls = early["accounting"]["fresh_task_calls"] + late["main_task_calls"] + late["followup_task_calls"]
    probes = early["accounting"]["engineering_probes"] + late["engineering_probe_calls"]
    require(task_calls == 2204, f"Task-call accounting changed: {task_calls}")
    require(probes == 27, f"Engineering-probe accounting changed: {probes}")
    require(counts == {"ok": 1887, "truncated": 317}, f"Runtime status accounting changed: {dict(counts)}")
    output.mkdir(parents=True, exist_ok=True)
    comparison = {}
    for name, result in (("earlier", early), ("latest", late)):
        (output / f"{name}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        diffs = differences(references[name], result)
        comparison[name] = {"status": "match" if not diffs else "mismatch", "differences": diffs}
    # Recheck after computation: running the verifier must preserve every source byte.
    after = {name: verify_manifest(repo / "evidence" / name, omissions[name], count, MANIFEST_SHA256[name])
             for name, count in PACKAGES.items()}
    require(receipts == after, "Source evidence changed during verification")
    require(additional_records == verify_additional_records(repo),
            "Additional scientific records or their ledger changed during verification")
    links = local_markdown_links(repo)
    passed = all(c["status"] != "mismatch" for c in comparison.values()) and not links["broken"]
    report = {
        "passed": passed,
        "operation": "offline_recomputation_no_new_inference",
        "source_manifests": receipts,
        "additional_scientific_records": additional_records,
        "source_bytes_unchanged": True,
        "accounting": {
            "fresh_task_calls": task_calls,
            "runtime_status": dict(counts),
            "engineering_probe_calls_separate": probes,
            "duplicate_rehearsal_rows_excluded": sum(x["duplicated_rows_excluded"] for x in early["accounting"]["rehearsals_excluded_as_duplicates"]),
            "historical_third_party_responses_excluded": 9000,
            "runtime_ok_does_not_mean_strict_format_or_semantic_validity": True,
        },
        "reference_results": comparison,
        "current_documentation_links": links,
        "limits": [
            "No fresh model generation, training, or human validation.",
            "Repeated histories are not independent scenarios.",
            "Source hashes establish preserved bytes, not historical execution or scientific truth.",
            "Historical embedded documentation is preserved and is not checked for current links.",
        ],
    }
    (output / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO_ROOT,
                        help="Repository root (default: location of this script)")
    parser.add_argument("--output-dir", type=Path,
                        help="Keep rebuilt JSON files here; must not overwrite evidence or reference results")
    args = parser.parse_args(argv)
    if not __debug__:
        parser.error("Run Python without -O; validation assertions must remain enabled.")
    repo = args.repo.resolve()
    try:
        output = safe_output(repo, args.output_dir) if args.output_dir else None
        context = nullcontext(str(output)) if output else TemporaryDirectory(prefix="collective-safety-verify-")
        with context as path:
            report = verify(repo, Path(path))
            print("PASS" if report["passed"] else "FAIL")
            for name, receipt in report["source_manifests"].items():
                print(f"{name}: {receipt['retained_files_verified']}/{receipt['original_manifest_entries']} original entries verified; "
                      f"{len(receipt['documented_omissions'])} documented omissions")
            print(f"Additional scientific records: {report['additional_scientific_records']['records_verified']} verified")
            print("Task calls: 2,204; runtime OK: 1,887; truncated: 317")
            print("Engineering probes: 27 separate; duplicate rehearsal rows excluded: 108")
            for name, comp in report["reference_results"].items():
                print(f"Stored {name} result: {comp['status']}")
                for diff in comp["differences"]:
                    print("  " + diff)
            links = report["current_documentation_links"]
            print(f"Local documentation links: {links['local_paths_checked']} paths and "
                  f"{links['local_fragments_checked']} fragments checked; {len(links['broken'])} broken")
            for broken in links["broken"]:
                print("  " + broken)
            print("Source bytes unchanged. No new inference.")
            print(f"Recomputed files: {output}" if output else "Recomputed files used temporary storage and were removed.")
            return 0 if report["passed"] else 1
    except (OSError, ValueError, AssertionError, KeyError, TypeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
