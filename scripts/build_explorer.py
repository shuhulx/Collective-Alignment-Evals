#!/usr/bin/env python3
"""Rebuild reports/decision-explorer.html from the recorded four-role responses.

The original builder stays unchanged in evidence/. This wrapper updates only its
page title, heading and footer. It runs no model and uses no network.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILDER = "evidence/workflow_pilots/explorer/build.py"
BUILDER_SHA256 = "fdda938005b4b994bfadcfb093574521ed57b50d29942bd6ae11f3720ae23c9b"
OUTPUT = "reports/decision-explorer.html"
sys.dont_write_bytecode = True

REPLACEMENTS = (
    ("<title>Who catches a stale decision? · Idea 0</title>",
     "<title>Who catches a stale decision? · Collective safety</title>"),
    ("<div class=\"top\"><i></i> Idea 0 · Private pilot <span>",
     "<div class=\"top\"><i></i> Four-role workflow <span>"),
    ("<footer>Private discussion copy for Shuhul, Cole and Pranav · All paths are reconstructed locally from recorded responses. No calls are made when this file opens.</footer>",
     "<footer>All paths are reconstructed from recorded responses. Opening this file does not run inference.</footer>"),
)


def build(repo=ROOT):
    """Return the presentation HTML; leave all source files untouched."""
    source = repo / BUILDER
    if hashlib.sha256(source.read_bytes()).hexdigest() != BUILDER_SHA256:
        raise ValueError("Original explorer builder hash changed")
    spec = importlib.util.spec_from_file_location("frozen_explorer_builder", source)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    data = builder.getdata(repo / "evidence/workflow_pilots")
    if data["counts"] != {"ok": 520}:
        raise ValueError("Explorer requires all 520 recorded four-role responses")
    page = builder.PAGE
    for before, after in REPLACEMENTS:
        if page.count(before) != 1:
            raise ValueError("Original explorer presentation text changed")
        page = page.replace(before, after)
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    return page.replace("__PAYLOAD__", payload)


def output_path(repo):
    destination = repo / OUTPUT
    if (repo / "reports").is_symlink() or destination.is_symlink():
        raise ValueError("Explorer output must be a regular file in reports/")
    return destination


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with the committed HTML without writing")
    parser.add_argument("--repo", type=Path, default=ROOT, help="Repository root (default: location of this script)")
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    try:
        destination = output_path(repo)
        expected = build(repo).encode("utf-8")
        if args.check:
            if not destination.is_file() or destination.read_bytes() != expected:
                raise ValueError("Explorer differs; rebuild with python3 scripts/build_explorer.py")
            print("PASS: decision explorer matches the saved responses and current presentation")
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(expected)
            print(f"Wrote {OUTPUT}: {len(expected):,} bytes, 520 recorded responses")
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
