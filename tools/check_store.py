"""Checks the whole record store on every change: a record that breaks any rule here fails the push.

  python -I tools/check_store.py --format <checkout of webspider999/negative-result-record>

1. Every record file validates against Negative Result Record 0.1 and sits at records/<number // 1000>/<ID>.json.
2. Its ID passes the check digits, is not a draft ID (DF9...), and is DF + its ledger number; its url is its own address.
3. The ledger (ledger/issued.jsonl) has one line for each ID and version, in order, with the same content hash; one source
   record has one ID; no number is used twice; a reserved number (the format's worked examples' IDs) is never issued;
   every run in the ledger is described in ledger/runs.json, its counts adding up to its records, and no run issued more
   records than it made.
4. Every ledger line has its record file, and no record file is missing from the ledger.
5. No draft ID appears anywhere in a record's text.
6. known-problems.json lists only issued IDs, every class with its lesson, how it was found and what a reader may get
   wrong, and counts that are its own.
"""
import argparse
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", required=True)
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("nrr", os.path.join(a.format, "nrr.py"))
    nrr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nrr)

    errors = []
    reserved = {r["number"]: r for r in json.load(open(os.path.join(ROOT, "ledger", "reserved.json")))["reserved"]}
    for n, r in reserved.items():
        if nrr.id_make(n) != r["id"]:
            errors.append(f"reserved {n}: {r['id']} is not its ID")
    path = os.path.join(ROOT, "ledger", "issued.jsonl")
    ledger = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    by_id, numbers, sources = {}, {}, {}
    for i, e in enumerate(ledger, 1):
        where = f"ledger line {i}"
        for k in ("id", "number", "version", "event", "date", "source", "draft_id", "content_hash", "checks"):
            if k not in e:
                errors.append(f"{where}: no {k}")
        if errors and errors[-1].startswith(where):
            continue
        if nrr.id_make(e["number"]) != e["id"] or not nrr.id_valid(e["id"]) or nrr.is_draft_id(e["id"]):
            errors.append(f"{where}: {e['id']} is not a valid issued ID for number {e['number']}")
        if numbers.setdefault(e["number"], e["id"]) != e["id"]:
            errors.append(f"{where}: number {e['number']} used twice")
        src = (e["source"]["name"], e["source"]["record_id"])
        if sources.setdefault(src, e["id"]) != e["id"]:
            errors.append(f"{where}: {src[1]} already has {sources[src]}")
        if e["number"] in reserved:
            errors.append(f"{where}: reserved number {e['number']} ({reserved[e['number']]['id']}) is never issued")
        versions = by_id.setdefault(e["id"], [])
        if e["version"] != len(versions) + 1:
            errors.append(f"{where}: {e['id']} version {e['version']} out of order")
        versions.append(e)

    files = {}
    for dirpath, _, names in os.walk(os.path.join(ROOT, "records")):
        for name in names:
            if name.endswith(".json"):
                files[name[:-5]] = os.path.join(dirpath, name)
    for df_id, p in sorted(files.items()):
        rec = json.load(open(p))
        errs, _ = nrr.validate(rec)
        errors += [f"{df_id}: {x}" for x in errs]
        if rec.get("id") != df_id:
            errors.append(f"{p}: holds {rec.get('id')}")
        if nrr.is_draft_id(df_id) or not nrr.id_valid(df_id):
            errors.append(f"{df_id}: not an issuable ID")
            continue
        want = os.path.join(ROOT, "records", f"{int(df_id[2:12]) // 1000:07d}", df_id + ".json")
        if os.path.abspath(p) != want:
            errors.append(f"{df_id}: in the wrong folder")
        if rec.get("url") != "https://deepfind.com/r/" + df_id:
            errors.append(f"{df_id}: url is not its own address")
        if re.search(r"DF9\d{11}", json.dumps(rec)):
            errors.append(f"{df_id}: a draft ID in its text")
        last = (by_id.get(df_id) or [None])[-1]
        if not last:
            errors.append(f"{df_id}: not in the ledger")
        elif last["version"] != rec.get("version") or last["content_hash"] != rec.get("content_hash"):
            errors.append(f"{df_id}: does not match its last ledger line")
    for df_id in by_id:
        if df_id not in files:
            errors.append(f"{df_id}: in the ledger, no record file")

    runs = {r["run"]: r for r in json.load(open(os.path.join(ROOT, "ledger", "runs.json"), encoding="utf-8"))["runs"]}
    for run in sorted({e.get("run") for e in ledger}):
        if run not in runs:
            errors.append(f"ledger/runs.json: run {run} issued records and is not described")
    for run, r in runs.items():
        c = r["counts_against_claim"]
        if sum(c.values()) != r["records"] or r["records"] > r["trials_read"]:
            errors.append(f"ledger/runs.json: run {run}'s counts do not add up")
        if len({e["id"] for e in ledger if e.get("run") == run}) > r["records"]:
            errors.append(f"ledger/runs.json: run {run} issued more records than it made")
    # known-problems.json (5 Dec 2026): every listed ID issued, every class complete, the count its own
    kp = json.load(open(os.path.join(ROOT, "known-problems.json"), encoding="utf-8"))
    issued_ids = {e["id"] for e in ledger}
    listed = set()
    for name, c in kp["classes"].items():
        if not all(c.get(k) for k in ("lesson", "found_by", "says")) or not isinstance(c.get("ids"), list):
            errors.append(f"known-problems.json: class {name} lacks its lesson, how it was found, what it says or its IDs")
        for i in c.get("ids", []):
            if i not in issued_ids:
                errors.append(f"known-problems.json: {name} lists {i}, which is not issued")
            listed.add(i)
    if kp.get("records_with_a_known_problem") != len(listed) or kp.get("issued") != len(issued_ids):
        errors.append("known-problems.json: its counts are not the IDs it lists and the issued records")
    # the README says how many: it must say the file's own count (fix round, 5 Dec 2026: three classes added moved
    # 142 to 145, and only a check keeps the sentence from going stale)
    said = re.search(r"(\d+) of the (\d+) have at\s+least one", open(os.path.join(ROOT, "README.md"), encoding="utf-8").read())
    if not said or (int(said.group(1)), int(said.group(2))) != (len(listed), len(issued_ids)):
        errors.append("README.md: its count of records with a known problem is not known-problems.json's")
    print(f"{len(files)} records, {len(ledger)} ledger lines, {len(reserved)} reserved numbers: "
          + ("all rules hold" if not errors else f"{len(errors)} problems"))
    for x in errors[:50]:
        print("  " + x)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
