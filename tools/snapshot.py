"""Builds the monthly snapshot of the record store (Day 10, 4 Dec 2026).

  python -I tools/snapshot.py --month 2026-12 --out snapshot

Writes, from the records in this checkout and nothing else:
  deepfind-records-<month>.jsonl         every record, one per line, in ID order (the store's files, parsed and re-written
                                          one per line: the same data as each record's own address)
  deepfind-records-<month>.jsonl.sha256  its SHA-256
  manifest.json                          what the snapshot holds: counts by source, kind, tier and version, the ID range,
                                          the format version, the store's commit, the licences, the file's SHA-256
  notes.md                               the release's text, said from the manifest

The snapshot workflow (.github/workflows/snapshot.yml) runs it once a month and publishes the four files as a GitHub
release named snapshot-<month>, only when the records or the ledger changed since the last snapshot. Each release is
archived by Zenodo with a DOI once this repository is linked to Zenodo; the archive is the repository at the release's tag.
The tools here are CC0.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIERS = ["deposited", "co_signed", "registry", "published", "reproduced"]   # the format's tiers, 1 to 5


def records():
    out = []
    for d, _, files in os.walk(os.path.join(ROOT, "records")):
        for f in files:
            if f.endswith(".json"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    out.append(json.load(fh))
    return sorted(out, key=lambda r: r["id"])


def commit():
    try:
        return subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def build(month, out_dir):
    if not re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])", month):
        raise SystemExit(f"--month must be YYYY-MM, not {month!r}")
    recs = records()
    if not recs:
        raise SystemExit("the store holds no records: no snapshot")
    os.makedirs(out_dir, exist_ok=True)
    name = f"deepfind-records-{month}.jsonl"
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
        "snapshot": f"snapshot-{month}",
        "month": month,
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
                  "release (and its DOI, where Zenodo has archived it).",
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    lines = [f"Every DeepFind record issued by this snapshot's commit: {len(recs):,} records, "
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
    ap.add_argument("--month", required=True)
    ap.add_argument("--out", default="snapshot")
    a = ap.parse_args()
    m = build(a.month, a.out)
    print(f"{m['snapshot']}: {m['records']} records, sha256 {m['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
