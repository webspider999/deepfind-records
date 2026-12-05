"""Builds the monthly snapshot of the record store (Day 10, 4 Dec 2026; named by the day it is cut since 5 Dec, A-83).

  python -I tools/snapshot.py --as-of 2026-12-31 --out snapshot

Writes, from the records in this checkout and nothing else:
  deepfind-records-<date>.jsonl          every record, one per line, in ID order (the store's files, parsed and re-written
                                          one per line: the same data as each record's own address)
  deepfind-records-<date>.jsonl.sha256   its SHA-256
  manifest.json                          what the snapshot holds: the date, counts by source, kind, tier, status and
                                          version, the ID range, the format version, the store's commit, the licences, the
                                          file's SHA-256
  notes.md                               the release's text, said from the manifest

The snapshot workflow (.github/workflows/snapshot.yml) runs it on the first of each month, as of the last day of the month
before, and publishes the first three files as a GitHub release named snapshot-<that date>, with notes.md as the release's
text, only when anything under records/ or ledger/ changed since the last snapshot. A snapshot holds every record whose
first issue in the ledger is on or before its date, each as its file stood when the snapshot was cut (the commit it is
built from); a date after today is refused. Zenodo archives each release (the repository at the release's tag) with a
DOI; this tool, run at that tag with the same --as-of, rebuilds the JSON Lines file byte for byte.
The tools here are CC0.
"""
import argparse
import collections
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIERS = ["deposited", "co_signed", "registry", "published", "reproduced"]   # the format's tiers, 1 to 5


def first_issued():
    """ID -> the date its first version was issued, from the ledger."""
    out = {}
    with open(os.path.join(ROOT, "ledger", "issued.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                x = json.loads(line)
                out[x["id"]] = min(out.get(x["id"], x["date"]), x["date"])
    return out


def records(as_of):
    """Every record whose first issue is on or before as_of (second blind read, 5 Dec 2026: --as-of named the files and
    filtered nothing, so a snapshot 'as of' 2000-01-01 held all 240)."""
    issued = first_issued()
    out = []
    for d, _, files in os.walk(os.path.join(ROOT, "records")):
        for f in files:
            if f.endswith(".json"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    r = json.load(fh)
                if r["id"] not in issued:
                    raise SystemExit(f"{r['id']} has a record file and no ledger line")
                if issued[r["id"]] <= as_of:
                    out.append(r)
    return sorted(out, key=lambda r: r["id"])


def commit():
    try:
        return subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def build(as_of, out_dir):
    try:
        if datetime.date.fromisoformat(as_of).isoformat() != as_of:
            raise ValueError
        if datetime.date.fromisoformat(as_of) > datetime.datetime.now(datetime.timezone.utc).date():
            raise SystemExit(f"--as-of {as_of} is after today: a snapshot holds only what has been issued")
    except ValueError:
        raise SystemExit(f"--as-of must be a date, YYYY-MM-DD, not {as_of!r}")
    recs = records(as_of)
    if not recs:
        raise SystemExit(f"no record had been issued by {as_of}: no snapshot")
    os.makedirs(out_dir, exist_ok=True)
    name = f"deepfind-records-{as_of}.jsonl"
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs).encode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    with open(os.path.join(out_dir, name), "wb") as fh:
        fh.write(data)
    with open(os.path.join(out_dir, name + ".sha256"), "w", encoding="utf-8") as fh:
        fh.write(f"{digest}  {name}\n")

    def count(key):
        return dict(sorted(collections.Counter(key(r) for r in recs).items()))

    with open(os.path.join(ROOT, "ledger", "issued.jsonl"), encoding="utf-8") as fh:
        ledger_lines = sum(1 for x in fh if x.strip())
    manifest = {
        "snapshot": f"snapshot-{as_of}",
        "as_of": as_of,
        "store": "https://github.com/webspider999/deepfind-records",
        "store_commit": commit(),
        "file": name,
        "sha256": digest,
        "bytes": len(data),
        "records": len(recs),
        "first_id": recs[0]["id"],
        "last_id": recs[-1]["id"],
        "ledger_lines": ledger_lines,
        "format": "Negative Result Record " + ", ".join(sorted({r["format_version"] for r in recs})),
        "format_spec": "https://github.com/webspider999/negative-result-record",
        "by_source": count(lambda r: r["source"]["name"]),
        "by_failure_type": count(lambda r: r["failure_type"]),
        "by_confidence_tier": {f"{t} (tier {TIERS.index(t) + 1} of 5)": c
                               for t, c in count(lambda r: r["confidence_tier"]).items()},
        "by_status": count(lambda r: r.get("status", "active")),
        "by_version": {str(k): v for k, v in count(lambda r: r.get("version", 1)).items()},
        "record_licence": sorted({r["record_licence"] for r in recs}),
        "source_licences": count(lambda r: r["source"]["licence"]),
        "credit": "Cite each record by its DeepFind ID and address, https://deepfind.com/r/<ID>; cite the snapshot by its "
                  "release, and by its DOI once Zenodo has archived it. Zenodo's archive is the repository at this release's "
                  "tag: tools/snapshot.py --as-of " + as_of + " run there rebuilds the JSON Lines file, to be checked against "
                  "sha256.",
        "coverage": "The records DeepFind had issued by this date, each after passing every check, not every failed attempt "
                    "there is: no record of something does not mean it was never tried.",
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    lines = [f"Every DeepFind record issued as of {as_of}: {len(recs):,} records, "
             f"{recs[0]['id']} to {recs[-1]['id']}, on {manifest['format']}.", ""]
    lines += [f"- {src}: {c:,}" for src, c in manifest["by_source"].items()]
    lines += ["", f"`{name}` holds every record, one per line, in ID order: the same data as each record's own address. "
              f"Its SHA-256 is `{digest}`. `manifest.json` gives the counts by source, kind, tier, status and version.", "",
              "DeepFind's own text in each record is CC BY 4.0: credit each record by its DeepFind ID and address. What a "
              "record takes from its source stays under the source's own terms, given in its `source.licence`. "
              "See AGENTS.md for the terms in plain words."]
    with open(os.path.join(out_dir, "notes.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True, help="the day the snapshot is cut, YYYY-MM-DD (UTC)")
    ap.add_argument("--out", default="snapshot")
    a = ap.parse_args()
    m = build(a.as_of, a.out)
    print(f"{m['snapshot']}: {m['records']} records, sha256 {m['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
