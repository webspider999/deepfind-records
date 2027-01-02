"""Checks the whole record store on every change: a record that breaks any rule here fails the push.

  python -I tools/check_store.py --format <checkout of webspider999/negative-result-record>

1. Every record file validates against Negative Result Record 0.1 and sits at records/<number // 1000, as 7 digits>/<ID>.json.
2. Its ID passes the check digits, is not a draft ID (DF9...), and is DF + its ledger number; its url is its own address.
3. The ledger (ledger/issued.jsonl) has one line for each ID and version, in order, with the same content hash; one source
   record has one ID; no number is used twice; a reserved number (the format's worked examples' IDs) is never issued;
   every run in the ledger is described in ledger/runs.json, its counts adding up to its records, and no run issued more
   records than it made.
4. Every ledger line has its record file, and no record file is missing from the ledger.
5. No draft ID appears anywhere in a record's text.
6. known-problems.json lists only issued IDs, every class with its lesson, how it was found (one of three) and what a reader may get
   wrong, a class that may change the answer saying so in its words, every withdrawal with its reason, and counts that are
   its own; README.md says its counts.
7. (lesson audit, 5 Dec 2026, A-89) The two worked examples' IDs stay reserved; every ledger date lies between the first
   issue (2026-12-04) and today; a stop reason a record quotes is the registry's own words (source.original_labels.
   whyStopped), apart from records listed as known problems of that class; the store's own documents are the approved
   ones (tools/approved-docs.json: change one in a commit that approves it with --approve-docs, so it shows as a reviewed
   change). What was published never changes across a push: tools/check_history.py.
8. (round 5, 6 Dec 2026) Earlier versions: a record's first ledger line is "issued", every later one "corrected", with why
   (a plain paragraph), changed (the fields that differ from the version before, exactly as the files show them) and
   material (true when any of them is a field a reader concludes from: MATERIAL). Every earlier version is kept at
   versions/<number // 1000, as 7 digits>/<ID>/v<N>.json, validates, and matches its ledger line's content hash; nothing
   else is in versions/. A version's dates.updated is its ledger date; dates.added stays the first issue's.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the format's two worked examples (SPEC.md, examples/), kept here apart from reserved.json so dropping one is seen
EXAMPLES = {1: "DF000000000195", 2: "DF000000000292"}
FIRST_ISSUE = "2026-12-04"
# the day by the clock the dates are written in, UTC, wherever the check runs (A-92: Toronto's evening read the UTC day's
# ledger lines as "after today")
TODAY = datetime.datetime.now(datetime.timezone.utc).date()
WITHDRAWN_BY = ("read by DeepFind's build", "read by a blind read", "read by a person")
FOUND_BY = ("scan, exact", "scan, to be read", "read by a person or a blind read", "read by the model check")
ANSWER_WORDS = "the record's answer is unclear, not yes"
CLASS_FIELDS = {"lesson", "found_by", "says", "ids", "answer_if_confirmed"}
# ledger/runs.json too: its step words say how the issued records were chosen, and a change to them is a reviewed one (A-91)
DOCS = ("README.md", "AGENTS.md", "LICENSE", "tools/LICENSE", "CITATION.cff", ".zenodo.json", "known-problems.json",
        "ledger/runs.json")
# what a run in ledger/runs.json may say, and the file's own description (A-90: a false field, "every record read by two
# clinicians", passed every check and would have gone into every snapshot's manifest)
RUN_FIELDS = {"run", "mapper", "source", "trials_read", "records", "counts_against_claim", "selection"}
RUNS_ABOUT = ("Each mapper run that issued records: what it read and made, written from the run's own files by the step that "
              "issues IDs, and how the issued records were chosen from what it made (selection: each step and how many "
              "records were left after it). A run's figures never change once written.")
APPROVED = os.path.join(ROOT, "tools", "approved-docs.json")
ELL = "\u2026"


def doc_hashes():
    return {f: hashlib.sha256(open(os.path.join(ROOT, f), "rb").read()).hexdigest()
            for f in DOCS if os.path.exists(os.path.join(ROOT, f))}


def norm_ws(t):
    return re.sub(r"\s+", " ", t).strip()


# the fields a reader concludes from (the design track's request 45): a correction to any of them is announced on the
# record's page; a change to the others (the first line's wording, tags, links) is shown in its history only
MATERIAL = {"claim", "counts_against_claim", "failure_type", "stop_reasons", "stop_reasons_by", "failure_degree",
            "failure_degree_by", "transferability", "tested_on", "method", "outcome", "confidence_tier", "advice"}
UNCOMPARED = {"id", "url", "version", "status", "withdrawal_reason", "content_hash", "dates"}


def changed_fields(a: dict, b: dict) -> list:
    """the top-level fields whose values differ between two versions of a record, the bookkeeping fields left out"""
    return sorted(k for k in (set(a) | set(b)) - UNCOMPARED if a.get(k) != b.get(k))


def check_withdrawals(files: dict) -> list:
    """ledger/withdrawn.jsonl: one line for each withdrawn record, its reason the record's own (21 Dec 2026: the store's
    first withdrawal, DF000000043263, had no ledger line, and check_history rightly refused the push)"""
    errors, seen = [], {}
    path = os.path.join(ROOT, "ledger", "withdrawn.jsonl")
    lines = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()] if os.path.exists(path) else []
    for i, w in enumerate(lines, 1):
        where = f"ledger/withdrawn.jsonl line {i}"
        if set(w) != {"id", "version", "event", "date", "reason", "found_by"} or w.get("event") != "withdrawn":
            errors.append(f"{where}: not the fields a withdrawal line holds")
            continue
        if w["id"] in seen:
            errors.append(f"{where}: {w['id']} withdrawn twice")
        seen[w["id"]] = w
        if w["id"] not in files:
            errors.append(f"{where}: {w['id']} has no record file")
            continue
        rec = json.load(open(files[w["id"]], encoding="utf-8"))
        if rec.get("status") != "withdrawn":
            errors.append(f"{where}: {w['id']} is not withdrawn")
        if rec.get("version") != w["version"] or rec.get("withdrawal_reason") != w["reason"]:
            errors.append(f"{where}: its version or reason is not {w['id']}'s own")
        if not FIRST_ISSUE <= str(w["date"]) <= TODAY.isoformat() or len(w["reason"]) < 40 or not w["found_by"]:
            errors.append(f"{where}: its date, reason or finder is missing or out of range")
    for df_id, p in files.items():
        rec = json.load(open(p, encoding="utf-8"))
        if rec.get("status") == "withdrawn" and df_id not in seen:
            errors.append(f"{df_id}: withdrawn, with no line in ledger/withdrawn.jsonl")
    return errors


def check_versions(by_id: dict, files: dict, nrr) -> list:
    errors, kept = [], {}
    vroot = os.path.join(ROOT, "versions")
    for dirpath, _, names in os.walk(vroot):
        for name in names:
            kept[os.path.relpath(os.path.join(dirpath, name), vroot)] = os.path.join(dirpath, name)
    wanted = set()
    for df_id, lines in by_id.items():
        for e in lines:
            where = f"{df_id} version {e['version']}"
            if e["version"] == 1:
                if e.get("event") != "issued":
                    errors.append(f"{where}: a first version's ledger line says {e.get('event')!r}, not 'issued'")
                continue
            if e.get("event") != "corrected":
                errors.append(f"{where}: a later version's ledger line says {e.get('event')!r}, not 'corrected'")
            if not isinstance(e.get("why"), str) or len(e.get("why", "")) < 40:
                errors.append(f"{where}: no why (a plain paragraph saying why it changed)")
            if not isinstance(e.get("changed"), list) or not e.get("changed"):
                errors.append(f"{where}: no list of the fields that changed")
            if not isinstance(e.get("material"), bool):
                errors.append(f"{where}: material is not true or false")
        n = len(lines)
        files_of = {}
        for k in range(1, n):
            rel = os.path.join(f"{int(df_id[2:12]) // 1000:07d}", df_id, f"v{k}.json")
            wanted.add(rel)
            if rel not in kept:
                errors.append(f"{df_id}: version {k} is not kept at versions/{rel}")
                continue
            rec = json.load(open(kept[rel]))
            files_of[k] = rec
            errs, _ = nrr.validate(rec)
            errors += [f"versions/{rel}: {x}" for x in errs]
            if rec.get("id") != df_id or rec.get("version") != k or rec.get("url") != "https://deepfind.com/r/" + df_id:
                errors.append(f"versions/{rel}: is not {df_id} version {k} at its own address")
            if rec.get("content_hash") != lines[k - 1]["content_hash"]:
                errors.append(f"versions/{rel}: does not match its ledger line's content hash")
        if df_id in files and n > 1:
            files_of[n] = json.load(open(files[df_id]))
        for k in range(2, n + 1):
            if k - 1 not in files_of or k not in files_of:
                continue
            a, b = files_of[k - 1], files_of[k]
            want = changed_fields(a, b)
            e = lines[k - 1]
            if e.get("changed") != want:
                errors.append(f"{df_id} version {k}: its ledger line says {e.get('changed')} changed; the files show {want}")
            if isinstance(e.get("material"), bool) and e["material"] != bool(set(want) & MATERIAL):
                errors.append(f"{df_id} version {k}: material is {e['material']}, but the fields that changed say "
                              f"{bool(set(want) & MATERIAL)}")
            if (b.get("dates") or {}).get("updated") != e["date"]:
                errors.append(f"{df_id} version {k}: dates.updated is not its ledger date {e['date']}")
            if (b.get("dates") or {}).get("added") != (a.get("dates") or {}).get("added"):
                errors.append(f"{df_id} version {k}: dates.added changed from the first issue's")
            if b.get("source", {}).get("record_id") != a.get("source", {}).get("record_id"):
                errors.append(f"{df_id} version {k}: a different source record from version {k - 1}")
    for rel in sorted(set(kept) - wanted):
        errors.append(f"versions/{rel}: no ledger line keeps this version")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", required=True)
    ap.add_argument("--approve-docs", action="store_true", help="record the store's documents as they are now as approved")
    a = ap.parse_args()
    if a.approve_docs:
        json.dump({"about": "SHA-256 of each of the store's own documents as last approved. Change a document only in a "
                            "commit that also changes this file (python -I tools/check_store.py --format <dir> "
                            "--approve-docs), so the change is a reviewed one.", "docs": doc_hashes()},
                  open(APPROVED, "w"), indent=1)
        open(APPROVED, "a").write("\n")
    spec = importlib.util.spec_from_file_location("nrr", os.path.join(a.format, "nrr.py"))
    nrr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nrr)

    errors = []
    reserved = {r["number"]: r for r in json.load(open(os.path.join(ROOT, "ledger", "reserved.json")))["reserved"]}
    for n, r in reserved.items():
        if nrr.id_make(n) != r["id"]:
            errors.append(f"reserved {n}: {r['id']} is not its ID")
    for n, i in EXAMPLES.items():
        if (reserved.get(n) or {}).get("id") != i:
            errors.append(f"ledger/reserved.json: {i}, a worked example's ID, is not reserved as number {n}")
    path = os.path.join(ROOT, "ledger", "issued.jsonl")
    ledger = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    records_seen = []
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
        if not FIRST_ISSUE <= str(e["date"]) <= TODAY.isoformat():
            errors.append(f"{where}: dated {e['date']}, before the first issue or after today")
        if e["number"] in reserved:
            errors.append(f"{where}: reserved number {e['number']} ({reserved[e['number']]['id']}) is never issued")
        versions = by_id.setdefault(e["id"], [])
        if e["version"] != len(versions) + 1:
            errors.append(f"{where}: {e['id']} version {e['version']} out of order")
        versions.append(e)

    verbatim_known = set(json.load(open(os.path.join(ROOT, "known-problems.json"), encoding="utf-8"))["classes"]
                         .get("stop_reason_quote_not_verbatim", {}).get("ids", []))
    files = {}
    for dirpath, _, names in os.walk(os.path.join(ROOT, "records")):
        for name in names:
            if name.endswith(".json"):
                files[name[:-5]] = os.path.join(dirpath, name)
    for df_id, p in sorted(files.items()):
        rec = json.load(open(p))
        records_seen.append(rec)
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
        why = (rec["source"].get("original_labels") or {}).get("whyStopped") or ""
        q = re.search(r'reason given: "([^"]*)"', rec.get("summary", ""))
        if q and why and df_id not in verbatim_known and any(
                len(x.strip()) >= 3 and norm_ws(x).rstrip(".") not in norm_ws(why).replace('"', "'")
                for x in q.group(1).split(ELL)):
            errors.append(f"{df_id}: the stop reason it quotes is not the registry's own words")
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
    errors += check_versions(by_id, files, nrr)
    errors += check_withdrawals(files)

    runs_doc = json.load(open(os.path.join(ROOT, "ledger", "runs.json"), encoding="utf-8"))
    runs = {r["run"]: r for r in runs_doc["runs"]}
    if runs_doc.get("about") != RUNS_ABOUT or set(runs_doc) != {"about", "runs"}:
        errors.append("ledger/runs.json: its description or its keys are not the ones check_store holds")
    for r in runs.values():
        if set(r) - RUN_FIELDS:
            errors.append(f"ledger/runs.json: run {r['run']} has fields no check holds: {', '.join(sorted(set(r) - RUN_FIELDS))}")
    for run in sorted({e.get("run") for e in ledger}):
        if run not in runs:
            errors.append(f"ledger/runs.json: run {run} issued records and is not described")
    for run, r in runs.items():
        c = r["counts_against_claim"]
        if sum(c.values()) != r["records"] or r["records"] > r["trials_read"]:
            errors.append(f"ledger/runs.json: run {run}'s counts do not add up")
        # how the issued records were chosen: each step leaves no more than the one before, starting from those that
        # count against their claim, and the last is the number this run issued (L-page-36)
        sel = [s["records"] for s in r.get("selection", [])]
        # 23 Dec 2026: a run a model wrote is issued whole, records that cannot say among them, so it starts from all it made
        start = r["records"] if r["mapper"].startswith("written by ") else c.get("yes")
        if sel and sel[0] != start:
            errors.append(f"ledger/runs.json: run {run}'s selection does not start from "
                          + ("the records it made" if start == r["records"] else "the records counting against their claim"))
        if r.get("selection") is not None and (not sel or sel[0] > r["records"] or any(b > a for a, b in zip(sel, sel[1:]))
                                              or sel[-1] != sum(1 for e in ledger if e.get("run") == run and e.get("version") == 1)):
            errors.append(f"ledger/runs.json: run {run}'s selection does not run from its records to the IDs it issued")
        if len({e["id"] for e in ledger if e.get("run") == run}) > r["records"]:
            errors.append(f"ledger/runs.json: run {run} issued more records than it made")
    # known-problems.json (5 Dec 2026): every listed ID issued, every class with all its fields, the count its own
    kp = json.load(open(os.path.join(ROOT, "known-problems.json"), encoding="utf-8"))
    issued_ids = {e["id"] for e in ledger}
    listed = set()
    for name, c in kp["classes"].items():
        if not all(c.get(k) for k in ("lesson", "found_by", "says")) or not isinstance(c.get("ids"), list):
            errors.append(f"known-problems.json: class {name} lacks its lesson, how it was found, what it says or its IDs")
        # how it was found is one of three (seventh blind read, A-91: "scan, exact" put on a class read by a person passed)
        if c.get("found_by") not in FOUND_BY:
            errors.append(f"known-problems.json: class {name}'s found_by {c.get('found_by')!r} is not one of {FOUND_BY}")
        # a class that may change the answer says so in its own words, and only such a class carries the answer (A-91:
        # the answer dropped, or the words softened to "may be read as unclear", passed)
        says_answer = ANSWER_WORDS in (c.get("says") or "")
        if says_answer != (c.get("answer_if_confirmed") == "unclear") or set(c) - CLASS_FIELDS:
            errors.append(f"known-problems.json: class {name}'s answer_if_confirmed and its words "
                          f"({ANSWER_WORDS!r}) do not go together, or it has a field the file does not define")
        for i in c.get("ids", []):
            if i not in issued_ids:
                errors.append(f"known-problems.json: {name} lists {i}, which is not issued")
            listed.add(i)
    if kp.get("records_with_a_known_problem") != len(listed) or kp.get("issued") != len(issued_ids):
        errors.append("known-problems.json: its counts are not the IDs it lists and the issued records")
    for w in kp.get("withdrawn_listings", []):
        if not (w.get("class") and w.get("reason") and w.get("date") and w.get("found_by") and w.get("ids")) or \
                any(i not in issued_ids for i in w["ids"]) or any(i in kp["classes"].get(w["class"], {}).get("ids", [])
                                                                    for i in w["ids"]):
            errors.append(f"known-problems.json: a withdrawal from {w.get('class')} lacks its reason, date or finder, or "
                          "names an ID that is not issued or is still listed in that class")
        # who found it is one of three, and the date is a real day not after today (A-92: a free-text finder and a
        # withdrawal dated 2027 passed)
        if w.get("found_by") not in WITHDRAWN_BY or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(w.get("date"))) or \
                not FIRST_ISSUE <= str(w.get("date")) <= TODAY.isoformat():
            errors.append(f"known-problems.json: a withdrawal from {w.get('class')} has a finder not in {WITHDRAWN_BY} "
                          "or a date before the first issue or after today")
        # every "… listed under <class> instead" it says is true (A-92: DF000000009507 was said to be relisted and was not)
        for ids, other in re.findall(r"((?:DF\d{12}(?:, | and )?)+) (?:is|are) listed under `?(\w+)`? instead", w.get("reason", "")):
            for i in re.findall(r"DF\d{12}", ids):
                # 1 Jan 2027: or it left that class since with a new version, which the file keeps
                if i not in kp["classes"].get(other, {}).get("ids", []) and not any(
                        x["class"] == other and x["id"] == i for x in kp.get("left_with_a_new_version", [])):
                    errors.append(f"known-problems.json: a withdrawal says {i} is listed under {other} instead; it is not")
    # the README says how many, and how many may have the wrong answer and in which class: each must be the file's own
    # (fix round, 5 Dec 2026: 142 to 145 went stale; A-91: "For 38" changed to "For 15" passed)
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    said = re.search(r"(\d+) of the (\d+) have at\s+least one", readme)
    # 20 Dec 2026: the classes check ClinicalTrials.gov records only, so the README counts them against those
    trial_ids = {e["id"] for e in ledger if (e.get("source") or {}).get("name", "ClinicalTrials.gov") == "ClinicalTrials.gov"}
    if not said or (int(said.group(1)), int(said.group(2))) != (len(listed), len(trial_ids)):
        errors.append("README.md: its count of records with a known problem is not known-problems.json's")
    answer_ids = {i for c in kp["classes"].values() if c.get("answer_if_confirmed") for i in c["ids"]}
    said = re.search(r"For ([\d,]+) of them the answer (?:is or )?may be", readme)
    if answer_ids and (not said or int(said.group(1).replace(",", "")) != len(answer_ids)):
        errors.append("README.md: its count of records whose answer may be wrong is not known-problems.json's")
    agents = open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8").read()
    # one licence everywhere it is named (A-92: CC0 put in AGENTS, CITATION or .zenodo.json for the records passed)
    zen = json.load(open(os.path.join(ROOT, ".zenodo.json"), encoding="utf-8"))
    cff = open(os.path.join(ROOT, "CITATION.cff"), encoding="utf-8").read()
    rec_lic = {r.get("record_licence") for r in records_seen}
    if rec_lic != {"CC-BY-4.0"} or zen.get("license") != "cc-by-4.0" or not re.search(r"(?m)^license: CC-BY-4\.0$", cff) \
            or "DeepFind's own text in each record is CC BY 4.0" not in agents \
            or "DeepFind's own text in the records is CC BY 4.0" not in cff \
            or "DeepFind's own text in each record is CC BY 4.0" not in re.sub(r"<[^>]+>", "", zen.get("description", "")) \
            or "Attribution 4.0 International" not in open(os.path.join(ROOT, "LICENSE"), encoding="utf-8").read():
        errors.append("the records' licence is not CC BY 4.0 in every place it is named (records, LICENSE, AGENTS.md, "
                      "CITATION.cff, .zenodo.json)")
    said = re.search(r"for ([\d,]+) the answer (?:is or )?may be", re.sub(r"\s+", " ", agents))
    if answer_ids and (not said or int(said.group(1).replace(",", "")) != len(answer_ids)):
        errors.append("AGENTS.md: its count of records whose answer may be wrong is not known-problems.json's")
    for name, c in kp["classes"].items():
        if c.get("answer_if_confirmed") and f"{len(c['ids'])} in `{name}`" not in re.sub(r"\s+", " ", readme):
            errors.append(f"README.md: does not give {name}'s count ({len(c['ids'])}) as known-problems.json has it")
    # a dated promise never outlives its date (A-89 item 11: "the first is due on 1 January 2027" and "from January 2027"
    # had no expiry check here; the site's covered /bulk only)
    months = "January February March April May June July August September October November December".split()
    today = TODAY
    for f in DOCS:
        path = os.path.join(ROOT, f)
        text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        for day, month, year in re.findall(r"(?:due on|from|is made on|comes on)\s+(?:(\d{1,2}) )?(" + "|".join(months)
                                           + r") (\d{4})", text):
            due = datetime.date(int(year), months.index(month) + 1, int(day or 1))
            if due < today:
                errors.append(f"{f}: promises something for {day + ' ' if day else ''}{month} {year}, which has passed")
    # nothing compiled or cached is published with the store (5 Dec 2026: a test's .pyc went into a commit)
    if os.path.isdir(os.path.join(ROOT, ".git")):
        import subprocess
        tracked = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True).stdout.split("\n")
        for f in tracked:
            if "__pycache__/" in f or f.endswith((".pyc", ".pyo")) or ".pytest_cache/" in f:
                errors.append(f"{f}: a compiled or cached file is tracked")
    # registry/clinicaltrials-gov.json (20 Dec 2026, deepfind-pipeline ctgov/names.py): what the search and the connector
    # read beside each record from its registry entry, one entry for each active ClinicalTrials.gov record and none for
    # anything else, each for its own trial
    nf = os.path.join(ROOT, "registry", "clinicaltrials-gov.json")
    if os.path.exists(nf):
        nd = json.load(open(nf, encoding="utf-8"))
        want = {}
        for df_id, p in files.items():
            r = json.load(open(p, encoding="utf-8"))
            if r["source"]["name"] == "ClinicalTrials.gov" and r.get("status", "active") == "active":
                want[df_id] = r["source"]["record_id"]
        got = nd.get("records", {})
        if set(got) != set(want):
            errors.append(f"registry/clinicaltrials-gov.json: {len(set(want) - set(got))} active trial records missing, "
                          f"{len(set(got) - set(want))} entries for no active trial record")
        for df_id, v in got.items():
            if df_id in want and v.get("nct") != want[df_id]:
                errors.append(f"registry/clinicaltrials-gov.json: {df_id} is for {v.get('nct')}, not its trial {want[df_id]}")
            if set(v) != {"nct", "interventions", "intervention_mesh", "arms"}:
                errors.append(f"registry/clinicaltrials-gov.json: {df_id} has fields other than nct, interventions, "
                              "intervention_mesh, arms")
        if not (nd.get("source") or {}).get("entries_read") or not nd.get("about"):
            errors.append("registry/clinicaltrials-gov.json: does not say what it is or which registry entries it was read from")
    approved = json.load(open(APPROVED)).get("docs", {}) if os.path.exists(APPROVED) else {}
    for f, h in doc_hashes().items():
        if approved.get(f) != h:
            errors.append(f"{f}: not the approved text (approve a reviewed change with --approve-docs)")
    for f in set(approved) - set(doc_hashes()):
        errors.append(f"{f}: approved, and missing")
    print(f"{len(files)} records, {len(ledger)} ledger lines, {len(reserved)} reserved numbers: "
          + ("all rules hold" if not errors else f"{len(errors)} problems"))
    for x in errors[:50]:
        print("  " + x)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
