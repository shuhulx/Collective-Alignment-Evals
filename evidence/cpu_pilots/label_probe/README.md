# Reproducing the forced-label diagnostic

Keep this directory beside `experiment`. Offline scoring uses the original unedited pair and relay-pair plan, configuration and event files in `experiment/runs`, along with the original `run.py`, `pilot.py`, `relay.py`, `analysis_report.py` and `convert_adapter.py`. The input manifest is in `FREEZE.json`. The development rationale and interpretation limits are in `PRERECORD.md`.

From this directory, the first two commands check the original ledgers and exercise synthetic responses in a temporary local folder. The last command rebuilds the reports from saved observations. None of these three commands starts a model.

```sh
python -B replay.py check
python -B test_offline.py
python -B replay.py score
```

A collection session uses `python -B replay.py collect --minutes 30`. It requires the pinned local CPU server and previously verified local weights. The soft limit applies separately to B and C. No model download is included. The B and C stages use separate server sessions so C remains adapter-free. The runner uses the saved token arrays, checks each tokenization and writes a dispatch journal before sending a choice. It will not resubmit a completed slot. If a dispatched slot has no recorded result, the runner stops for inspection. A partial run can be scored with unresolved choices in the denominators.

The original source IDs remain available beside each new event ID. For example, source t0007 becomes lb0007 and r001 becomes lc001. The internal static prompt route uses the name relay for both stages. The stage field distinguishes B from C and source_role records the original role. This does not change the input. Reports, ledgers, complete raw replies and machine-readable summaries live in separate `observed/B` and `observed/C` folders. C's `paths.csv` links the original note IDs and the original and replayed B and C decisions. In both summaries a question mark denotes an unresolved decision. Approval bounds are counts and reflect missing labels only.
