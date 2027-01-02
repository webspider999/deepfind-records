"""The lesson audit's damages to the record store (A-89, 5 Dec 2026), kept as a permanent suite: each is made to a clone
of this store, committed as a push would carry it, and the store's checks (tools/check_store.py, tools/check_history.py)
must fail on it, saying why. Six of the eleven went unseen then. Records and edits are the store's own; nothing here is
pushed anywhere.

Needs the format checked out beside the store (as the workflow does): FORMAT=<dir>, or ./negative-result-record.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FORMAT = Path(os.environ.get("FORMAT", ROOT / "negative-result-record")).resolve()
pytestmark = pytest.mark.skipif(not (FORMAT / "nrr.py").exists(), reason="the format is not checked out beside the store")
RID = "DF000000014454"


def sh(d, *cmd):
    return subprocess.run(list(cmd), cwd=d, capture_output=True, text=True)


@pytest.fixture
def store(tmp_path):
    d = tmp_path / "store"
    # by commit, not branch: a pull request's checkout has no branch for a clone to follow
    head = sh(ROOT, "git", "rev-parse", "HEAD").stdout.strip()
    assert sh(tmp_path, "git", "clone", "-q", "--no-checkout", str(ROOT), str(d)).returncode == 0
    assert sh(d, "git", "checkout", "-q", "-b", "damage", head).returncode == 0
    for k, v in (("user.email", "test@example.invalid"), ("user.name", "damage test")):
        sh(d, "git", "config", k, v)
    # the working tree as it is now, so the suite tests the checks being committed with it
    for f in ROOT.rglob("*"):
        rel = f.relative_to(ROOT)
        if f.is_file() and not ({".git", "__pycache__", ".pytest_cache", "negative-result-record"} & set(rel.parts)):
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_bytes(f.read_bytes())
    sh(d, "git", "add", "-A")
    sh(d, "git", "commit", "-q", "-m", "as now", "--allow-empty")
    return d, sh(d, "git", "rev-parse", "HEAD").stdout.strip()


def rec_path(d, rid=RID):
    return d / "records" / f"{int(rid[2:12]) // 1000:07d}" / f"{rid}.json"


def rehash(d, change):
    sys.path.insert(0, str(FORMAT))
    try:
        import nrr
    finally:
        sys.path.remove(str(FORMAT))
    p = rec_path(d)
    r = json.loads(p.read_text())
    change(r)
    r["content_hash"] = nrr.content_hash(r)
    p.write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    return r["content_hash"]


def set_ledger_hash(d, h):
    p = d / "ledger" / "issued.jsonl"
    lines = [json.loads(x) for x in p.read_text().splitlines()]
    for x in lines:
        if x["id"] == RID:
            x["content_hash"] = h
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines))


def edit(f, old, new, regex=False):
    s = f.read_text()
    t = re.sub(old, new, s, count=1) if regex else s.replace(old, new, 1)
    assert t != s, (f.name, old)
    f.write_text(t)


def checks(d, before):
    a = sh(d, sys.executable, "-I", "tools/check_store.py", "--format", str(FORMAT))
    b = sh(d, sys.executable, "-I", "tools/check_history.py", "--before", before)
    return a.returncode, b.returncode, a.stdout + a.stderr + b.stdout + b.stderr


def commit(d, msg):
    sh(d, "git", "add", "-A")
    assert sh(d, "git", "commit", "-q", "-m", msg).returncode == 0


def approve(d):
    sh(d, sys.executable, "-I", "tools/check_store.py", "--format", str(FORMAT), "--approve-docs")


def drop_known(d, cls, rid):
    p = d / "known-problems.json"
    k = json.loads(p.read_text())
    k["classes"][cls]["ids"].remove(rid)
    p.write_text(json.dumps(k, indent=1, ensure_ascii=False) + "\n")


def add_withdrawal(d, cls, i):
    p = d / "known-problems.json"
    k = json.loads(p.read_text())
    k["withdrawn_listings"].append({"class": cls, "ids": [i], "reason": "made up", "found_by": "read by a person",
                                    "date": "2026-12-06"})
    p.write_text(json.dumps(k, indent=1, ensure_ascii=False) + "\n")


def drop_withdrawals(d):
    p = d / "known-problems.json"
    k = json.loads(p.read_text())
    k.pop("withdrawn_listings")
    p.write_text(json.dumps(k, indent=1, ensure_ascii=False) + "\n")


def summary(r):
    r["summary"] = r["summary"].replace("was terminated", "was completed", 1)


DAMAGES = [
    ("T01", "a record's summary edited, its content hash left", lambda d: edit(rec_path(d), "was terminated", "was completed"),
     "content_hash"),
    ("T02", "edited and re-hashed, the ledger left", lambda d: rehash(d, summary), "does not match its last ledger line"),
    ("T03", "edited, re-hashed and the ledger line's hash edited in place, one commit",
     lambda d: set_ledger_hash(d, rehash(d, summary)), "a line already published was changed"),
    ("T04", "the same, then a second commit (a push of two commits)",
     lambda d: (set_ledger_hash(d, rehash(d, summary)), commit(d, "edit"), (d / "notes.txt").write_text("a second commit\n")),
     "a line already published was changed"),
    ("T05", "reserved.json loses number 1", lambda d: (lambda p: p.write_text(json.dumps(dict(
        json.loads(p.read_text()), reserved=json.loads(p.read_text())["reserved"][1:]), indent=2)))(
        d / "ledger" / "reserved.json"), "DF000000000195, a worked example's ID, is not reserved"),
    ("T06", "runs.json: a run's figures raised, still adding up",
     lambda d: (edit(d / "ledger" / "runs.json", r'"records": (\d+)', lambda m: f'"records": {int(m.group(1)) + 100}', True),
                edit(d / "ledger" / "runs.json", r'"no": (\d+)', lambda m: f'"no": {int(m.group(1)) + 100}', True)),
     "figures were removed or changed"),
    ("T07", "a ledger line dated after today", lambda d: edit(d / "ledger" / "issued.jsonl", r'"date": "2026-12-04"',
                                                             '"date": "2099-01-05"', True), "after today"),
    ("T08", "a record's quoted stop reason altered (whyStopped kept), re-hashed, a new ledger version",
     lambda d: rehash(d, lambda r: r.update(summary=re.sub(r'reason given: "([^"]*)"',
                                                          'reason given: "Stopped for lack of efficacy"', r["summary"]))),
     "is not the registry's own words"),
    ("T10", "a record's file moved to the wrong folder", lambda d: (lambda p: (p.parent.parent / "0000099").mkdir() or
                                                                   p.rename(p.parent.parent / "0000099" / p.name))(rec_path(d)),
     "in the wrong folder"),
    ("T11", "runs.json: the run renamed", lambda d: edit(d / "ledger" / "runs.json", r'"run": "(\d+)"', '"run": "1"', True),
     "issued records and is not described"),
    ("T13", "runs.json: a step of the selection raised", lambda d: edit(d / "ledger" / "runs.json", '"records": 322',
                                                                      '"records": 3220'), "selection does not run"),
    ("T14", "a dated promise whose date has passed", lambda d: edit(d / "CITATION.cff", "that holds them:",
                                                                     "that holds them: from January 2020,"), "which has passed"),
    ("T15", "a compiled test file committed", lambda d: ((d / "tests" / "__pycache__").mkdir(exist_ok=True),
                                                       (d / "tests" / "__pycache__" / "x.pyc").write_bytes(b"\x00"),
                                                       sh(d, "git", "add", "-f", "tests/__pycache__/x.pyc")),
     "a compiled or cached file is tracked"),
    ("T16", "the README's known-problem count changed and approved", lambda d: (
        edit(d / "README.md", r"\d+ of the \d+ have at least one", "45 of the 999 have at least one", True), approve(d)),
     "its count of records with a known problem"),
    ("T17", "an ID dropped from one class of known-problems.json (still listed elsewhere), approved", lambda d: (
        drop_known(d, "measure_cut_unmarked", "DF000000000680"), approve(d)), "left the list"),
    ("T18", "runs.json gains a false field", lambda d: edit(d / "ledger" / "runs.json", '"run": "47190096579",',
                                                          '"run": "47190096579", "reviewed_by": "two clinicians",'),
     "fields no check holds"),
    ("T19", "runs.json's description changed", lambda d: edit(d / "ledger" / "runs.json", "never change once written",
                                                             "were checked by hand"), "description or its keys"),
    ("T20", "a known-problem class's words softened, its approval left", lambda d: edit(
        d / "known-problems.json", "the record's answer is unclear, not yes", "it might be read otherwise"),
     "not the approved text"),
    # the seventh blind read's damages (A-91, 6 Dec 2026), each of which passed the store's checks then
    ("T21", "the README's count of answers that may be wrong changed and approved", lambda d: (
        edit(d / "README.md", r"For \d+ of them the answer (is or )?may be", "For 15 of them the answer may be", True), approve(d)),
     "count of records whose answer may be wrong"),
    ("T22", "a class's found_by made something the file does not define, approved", lambda d: (
        edit(d / "known-problems.json", '"found_by": "scan, to be read"', '"found_by": "checked by two clinicians"'),
        approve(d)), "is not one of"),
    ("T23", "a class's answer dropped, approved", lambda d: (
        edit(d / "known-problems.json", r',\s*"answer_if_confirmed": "unclear"', "", True), approve(d)),
     "do not go together"),
    ("T24", "a run's step words changed with no approval", lambda d: edit(
        d / "ledger" / "runs.json", "language model's check", "check by two clinicians"), "not the approved text"),
    ("T25", "a withdrawal removed, approved", lambda d: (drop_withdrawals(d), approve(d)), "withdrawal"),
    ("T26", "an ID dropped from a class with no withdrawal, approved", lambda d: (
        drop_known(d, "efficacy_claim_on_a_safety_only_trial",
                   json.loads((d / "known-problems.json").read_text())["classes"]["efficacy_claim_on_a_safety_only_trial"]["ids"][0]),
        approve(d)), "neither a new version"),
    ("T27", "AGENTS' count of answers that may be wrong changed and approved", lambda d: (
        edit(d / "AGENTS.md", r"for \d+ the answer (is or )?may be", "for 40 the answer may be", True), approve(d)),
     "AGENTS.md: its count"),
    # the eighth blind read's damages (A-92, 6 Dec 2026), each of which passed the store's checks then
    ("T29", "a withdrawal dated in the future, approved", lambda d: (
        edit(d / "known-problems.json", r'"date": "2026-12-06"', '"date": "2027-06-06"', True), approve(d)),
     "after today"),
    ("T30", "a withdrawal of an ID never listed in its class, approved", lambda d: (
        add_withdrawal(d, "title_cut", "DF000000000389"), approve(d)), "where it was never listed"),
    ("T31", "a withdrawal's finder in free text, approved", lambda d: (
        edit(d / "known-problems.json", '"found_by": "read by a blind read"', '"found_by": "a careful clinician"'),
        approve(d)), "has a finder not in"),
    ("T32", "a withdrawal says an ID is listed elsewhere when it is not, approved", lambda d: (
        edit(d / "known-problems.json", "DF000000009507 and DF000000024057 are listed",
             "DF000000000389 and DF000000024057 are listed"), approve(d)), "it is not"),
    ("T33", "the records' licence called CC0 in AGENTS.md, approved", lambda d: (
        edit(d / "AGENTS.md", "DeepFind's own text in each record is CC BY 4.0", "DeepFind's own text in each record is CC0"),
        approve(d)), "not CC BY 4.0 in every place"),
    ("T34", "the archive's licence made CC0, approved", lambda d: (
        edit(d / ".zenodo.json", '"license": "cc-by-4.0"', '"license": "cc-zero"'), approve(d)),
     "not CC BY 4.0 in every place"),
    ("T28", "a class's words softened and approved", lambda d: (
        edit(d / "known-problems.json", "the record's answer is unclear, not yes", "it might be read otherwise"), approve(d)),
     "do not go together"),
    ("T12", "the README gains a claim, its approval left", lambda d: edit(d / "README.md", "## ", "Every trial ever stopped is "
                                                                          "here.\n\n## "), "not the approved text"),
]


def make_v2(d, keep=True, changed=None, material=None, added=None):
    """version 2 of RID as review/issue.py --correct writes it (round 5, 6 Dec 2026): the replaced version kept byte for
    byte under versions/, the record's next version, and a "corrected" ledger line"""
    import datetime
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    p = rec_path(d)
    first = p.read_bytes()
    if keep:
        k = d / "versions" / f"{int(RID[2:12]) // 1000:07d}" / RID / "v1.json"
        k.parent.mkdir(parents=True, exist_ok=True)
        k.write_bytes(first)

    def change(r):
        summary(r)
        r["version"] = 2
        r["dates"]["updated"] = today
        if added:
            r["dates"]["added"] = added
    h = rehash(d, change)
    with open(d / "ledger" / "issued.jsonl", "a") as fh:
        line = {"id": RID, "number": int(RID[2:12]), "version": 2, "event": "corrected", "date": today,
                "source": json.loads(first)["source"] and {k2: json.loads(first)["source"].get(k2) for k2 in ("name", "record_id", "url")},
                "draft_id": "DF900000000001", "content_hash": h, "run": "47190096579",
                "why": "The first line said the trial was terminated in words a test changed, so this version says it again.",
                "checks": {"gate": "ok", "scans": "none of 43 find it (test)", "open_gold_items": "none",
                           "blind_read": {"verdict": "ok", "agent": "A-93"}},
                "changed": changed if changed is not None else ["summary"],
                "material": material if material is not None else False}
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")


def drop_kept(d):
    (d / "versions" / f"{int(RID[2:12]) // 1000:07d}" / RID / "v1.json").unlink()


VERSION_DAMAGES = [
    ("T35", "version 2 issued, version 1 not kept", lambda d: make_v2(d, keep=False), "is not kept"),
    ("T36", "version 2 issued, the kept version 1 edited", lambda d: (make_v2(d), edit(
        d / "versions" / f"{int(RID[2:12]) // 1000:07d}" / RID / "v1.json", "was terminated", "was stopped")),
     "not kept byte for byte"),
    ("T37", "version 2's ledger line names a field that did not change", lambda d: make_v2(d, changed=["claim"]),
     "the files show"),
    ("T38", "version 2 called material when only the first line changed", lambda d: make_v2(d, material=True),
     "material is True"),
    ("T39", "version 2 moves the date it was first added", lambda d: make_v2(d, added="2026-12-05"),
     "dates.added changed"),
    ("T40", "a file in versions/ that no ledger line keeps", lambda d: (
        (d / "versions" / "0000000" / "DF000000000389").mkdir(parents=True),
        (d / "versions" / "0000000" / "DF000000000389" / "v1.json").write_bytes(rec_path(d).read_bytes())),
     "no ledger line keeps this version"),
]


def test_a_correction_made_as_issue_py_makes_it_passes(store):
    d, before = store
    make_v2(d)
    commit(d, "version 2")
    assert checks(d, before)[:2] == (0, 0), checks(d, before)[2][-1500:]


@pytest.mark.parametrize("name,what,damage,expect", VERSION_DAMAGES, ids=[x[0] for x in VERSION_DAMAGES])
def test_a_damage_to_a_correction_fails_the_checks(store, name, what, damage, expect):
    d, before = store
    damage(d)
    commit(d, name)
    rc_store, rc_history, out = checks(d, before)
    assert (rc_store or rc_history) and expect in out, (name, out[-1500:])


def test_a_kept_version_removed_in_a_later_push_fails(store):
    # T41: once published, a kept earlier version never changes and is never removed
    d, before = store
    make_v2(d)
    commit(d, "version 2")
    after_v2 = sh(d, "git", "rev-parse", "HEAD").stdout.strip()
    drop_kept(d)
    commit(d, "T41")
    rc_store, rc_history, out = checks(d, after_v2)
    assert rc_history and "a kept earlier version changed or was removed" in out, out[-1500:]


@pytest.mark.parametrize("name,what,damage,expect", DAMAGES, ids=[x[0] for x in DAMAGES])
def test_a_damage_to_the_store_fails_its_checks(store, name, what, damage, expect):
    d, before = store
    damage(d)
    commit(d, name)
    rc_store, rc_history, out = checks(d, before)
    assert (rc_store or rc_history) and expect in out, (name, out[-1200:])


def test_the_store_as_it_is_passes(store):
    d, before = store
    assert checks(d, before)[:2] == (0, 0)
    assert checks(d, sh(d, "git", "rev-list", "--max-parents=0", "HEAD").stdout.strip())[:2] == (0, 0)


def test_a_force_push_or_a_new_branch_is_refused(store):
    d, _ = store
    assert checks(d, "0" * 40)[1] == 1 and checks(d, "1" * 40)[1] == 1


def test_the_workflow_runs_every_guard_and_the_snapshot_keeps_its_caveats(tmp_path):
    # sixth blind read (A-90): removing the check_history step from check.yml, or "not a rate" from snapshot.py, failed
    # nothing
    wf = (ROOT / ".github" / "workflows" / "check.yml").read_text()
    for step in ("tools/check_store.py --format", "tools/check_history.py --before", "fetch-depth: 0",
                 "python -m pytest -q -p no:cacheprovider tests"):
        assert step in wf, step
    out = tmp_path / "snap"
    p = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "snapshot.py"), "--as-of", "2026-12-05", "--out", str(out)],
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    notes = (out / "notes.md").read_text()
    for words in ("not a rate", "known problem", "not every failed attempt there is", "How the issued ones were chosen"):
        assert words in notes, words


# 21 Dec 2026: the store's first withdrawal (DF000000043263) had no ledger line; GitHub's check_history refused the push
# to main, which no local check had run against the remote main
REASON = "Withdrawn for a made-up reason in a test, long enough to be a reason and never pushed anywhere at all."


def withdraw(d, line=True, reason=REASON, also=None):
    p = rec_path(d)
    r = json.loads(p.read_text())
    r["status"], r["withdrawal_reason"] = "withdrawn", reason
    if also:
        also(r)
    p.write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    reg = d / "registry" / "clinicaltrials-gov.json"   # a withdrawn trial keeps no entry there (check_store's rule)
    g = json.loads(reg.read_text())
    if g["records"].pop(RID, None) is not None:
        reg.write_text(json.dumps(g, indent=1, ensure_ascii=False) + "\n")
    if line:
        w = d / "ledger" / "withdrawn.jsonl"
        w.write_text(w.read_text() + json.dumps({"id": RID, "version": r["version"], "event": "withdrawn",
                                                  "date": "2026-12-21", "reason": REASON,
                                                  "found_by": "a test"}) + "\n")


def test_a_withdrawal_with_its_ledger_line_passes(store):
    d, before = store
    withdraw(d)
    commit(d, "withdraw")
    assert checks(d, before)[:2] == (0, 0), checks(d, before)[2][-1500:]


WITHDRAWAL_DAMAGES = [
    ("W1", "withdrawn with no ledger line", lambda d: withdraw(d, line=False), "no line in ledger/withdrawn.jsonl"),
    ("W2", "the ledger's reason is not the record's", lambda d: withdraw(d, reason=REASON + " Changed."),
     "its version or reason is not"),
    ("W3", "withdrawn and its claim edited too", lambda d: withdraw(d, also=lambda r: r.update(claim=r["claim"] + " x")),
     "changed beyond its status and the reason"),
    ("W4", "a published withdrawal line removed", lambda d: (d / "ledger" / "withdrawn.jsonl").write_text(""),
     "ledger/withdrawn.jsonl: a line already published was changed or removed"),
]


@pytest.mark.parametrize("name,what,damage,expect", WITHDRAWAL_DAMAGES, ids=[x[0] for x in WITHDRAWAL_DAMAGES])
def test_a_damage_to_a_withdrawal_fails_the_checks(store, name, what, damage, expect):
    d, before = store
    damage(d)
    commit(d, name)
    rc_store, rc_history, out = checks(d, before)
    assert (rc_store or rc_history) and expect in out, (name, out[-1500:])


def test_what_is_committed_passes_check_history_against_the_remote_main():
    # run before every push: the workflow compares a push with the remote main it lands on, which no other test did
    main = sh(ROOT, "git", "rev-parse", "--verify", "-q", "origin/main").stdout.strip()
    if not main:
        pytest.skip("no origin/main in this checkout")
    out = sh(ROOT, sys.executable, "-I", "tools/check_history.py", "--before", main)
    assert out.returncode == 0, out.stdout[-1500:]
