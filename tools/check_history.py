"""What the store has published never changes, across a whole push (lesson audit, 5 Dec 2026, A-89: the workflow compared
the ledger with the last commit only, so a record edited and its ledger line re-hashed in one commit, then any second
commit, went through; reserved.json could lose a number and runs.json could raise a run's figures unseen).

  python -I tools/check_history.py --before <commit>

Against <commit> (the push's `before`, or a pull request's base):
1. ledger/issued.jsonl only grows: its old lines are the first lines of the new file, byte for byte.
2. ledger/reserved.json only grows: every reserved number stays, unchanged.
3. ledger/runs.json only grows: every run it described stays, its figures and its selection's numbers unchanged.
4b. An issued record leaves a class of known-problems.json only with a new version of it in the same push (A-90) or a
    withdrawal with its reason (A-91), and a withdrawal stays.
4. An issued record's file changes only with a new ledger line for its ID in the same push (a new version), and is
   never removed or moved; the version it replaces is kept, byte for byte, under versions/ (round 5, 6 Dec 2026).
5. A kept earlier version (versions/...) never changes and is never removed.
6. ledger/withdrawn.jsonl only grows. A record withdrawn in the push (a new line there) may change only its status, to
   withdrawn, and gain its withdrawal_reason (21 Dec 2026: the first withdrawal had no ledger line).
Prints what changed, never record text. A <commit> that is not in the history (a new branch, a force push) fails: the
store's main allows neither.
"""
import argparse
import json
import subprocess
import sys


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def at(commit, path):
    p = git("show", f"{commit}:{path}")
    return p.stdout if p.returncode == 0 else None


def compare(old, new):
    """old, new: {path: text or None} for the ledger files and {"records": {path: text}}. Returns problems."""
    errs = []
    ol, nl = (old["ledger/issued.jsonl"] or "").splitlines(), (new["ledger/issued.jsonl"] or "").splitlines()
    if nl[:len(ol)] != ol:
        errs.append("ledger/issued.jsonl: a line already published was changed or removed")
    added = {json.loads(x)["id"] for x in nl[len(ol):] if x.strip()}
    ow, nw = (old.get("ledger/withdrawn.jsonl") or "").splitlines(), (new.get("ledger/withdrawn.jsonl") or "").splitlines()
    if nw[:len(ow)] != ow:
        errs.append("ledger/withdrawn.jsonl: a line already published was changed or removed")
    withdrawn_now = {json.loads(x)["id"] for x in nw[len(ow):] if x.strip()}
    if old["ledger/reserved.json"]:
        o = {r["number"]: r for r in json.loads(old["ledger/reserved.json"])["reserved"]}
        n = {r["number"]: r for r in json.loads(new["ledger/reserved.json"] or '{"reserved": []}')["reserved"]}
        for k, r in o.items():
            if n.get(k) != r:
                errs.append(f"ledger/reserved.json: reserved number {k} ({r['id']}) was removed or changed")
    if old["ledger/runs.json"]:
        o = {r["run"]: r for r in json.loads(old["ledger/runs.json"])["runs"]}
        n = {r["run"]: r for r in json.loads(new["ledger/runs.json"] or '{"runs": []}')["runs"]}
        for k, r in o.items():
            # every figure a run had stays; a step's words may be made plainer, never its number or the steps' order
            same = k in n and all(n[k].get(f) == v for f, v in r.items() if f != "selection")
            os_, ns = r.get("selection"), n.get(k, {}).get("selection")
            if os_ is not None and (ns is None or [s["records"] for s in os_] != [s["records"] for s in ns]):
                same = False
            if not same:
                errs.append(f"ledger/runs.json: run {k}'s figures were removed or changed")
    if old.get("known-problems.json"):
        # by class: an ID dropped from one class while listed under another still went unseen (A-90)
        o_pairs = {(k, i) for k, c in json.loads(old["known-problems.json"])["classes"].items() for i in c["ids"]}
        n_pairs = {(k, i) for k, c in json.loads(new["known-problems.json"] or '{"classes": {}}')["classes"].items()
                   for i in c["ids"]}
        new_kp = json.loads(new["known-problems.json"] or '{"classes": {}}')
        withdrawn = {(w["class"], i) for w in new_kp.get("withdrawn_listings", []) for i in w.get("ids", [])
                     if w.get("reason")}
        for k, i in sorted(o_pairs - n_pairs):
            if i not in added and (k, i) not in withdrawn:
                errs.append(f"known-problems.json: {i} left the list ({k}) with neither a new version of its record nor a "
                            "withdrawal with its reason (A-90, A-91)")
        # a withdrawal takes out only what was listed in that class before, or was already published (A-92: a withdrawal of
        # an ID never listed in the class passed)
        o_w0 = {(w["class"], i) for w in json.loads(old["known-problems.json"]).get("withdrawn_listings", [])
                for i in w.get("ids", [])}
        for k, i in sorted({(w["class"], i) for w in new_kp.get("withdrawn_listings", []) for i in w.get("ids", [])}
                           - o_w0 - o_pairs):
            errs.append(f"known-problems.json: a withdrawal takes {i} out of {k}, where it was never listed")
        # a withdrawal, once published, stays (A-91 follow-up: it is the only trace of a listing found wrong)
        o_w = {(w["class"], i) for w in json.loads(old["known-problems.json"]).get("withdrawn_listings", [])
               for i in w.get("ids", [])}
        n_w = {(w["class"], i) for w in new_kp.get("withdrawn_listings", []) for i in w.get("ids", [])}
        if o_w - n_w:
            errs.append(f"known-problems.json: a withdrawal was removed ({sorted(o_w - n_w)[:3]})")
    for path, text in old["records"].items():
        rid = path.rsplit("/", 1)[-1][:-5]
        if path not in new["records"]:
            errs.append(f"{path}: an issued record's file was removed or moved")
        elif new["records"][path] != text and rid not in added and rid in withdrawn_now:
            a, b = json.loads(text), json.loads(new["records"][path])
            if b.get("status") != "withdrawn" or "withdrawal_reason" not in b or \
                    {k: v for k, v in a.items() if k not in ("status", "withdrawal_reason")} != \
                    {k: v for k, v in b.items() if k not in ("status", "withdrawal_reason")}:
                errs.append(f"{path}: withdrawn, but changed beyond its status and the reason")
        elif new["records"][path] != text and rid not in added:
            errs.append(f"{path}: an issued record changed with no new ledger line for it")
        elif new["records"][path] != text:
            # the version it replaces is kept as it was published
            old_v = json.loads(text)["version"]
            kept = f"versions/{path.split('/')[1]}/{rid}/v{old_v}.json"
            if new.get("versions", {}).get(kept) != text:
                errs.append(f"{path}: replaced, but version {old_v} is not kept byte for byte at {kept}")
    for path, text in (old.get("versions") or {}).items():
        if new.get("versions", {}).get(path) != text:
            errs.append(f"{path}: a kept earlier version changed or was removed")
    return errs


def snapshot(commit):
    files = {p: at(commit, p) for p in ("ledger/issued.jsonl", "ledger/reserved.json", "ledger/runs.json",
                                        "ledger/withdrawn.jsonl", "known-problems.json")}
    ls = git("ls-tree", "-r", "--name-only", commit, "records").stdout.split()
    files["records"] = {p: at(commit, p) for p in ls if p.endswith(".json")}
    lv = git("ls-tree", "-r", "--name-only", commit, "versions").stdout.split()
    files["versions"] = {p: at(commit, p) for p in lv if p.endswith(".json")}
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    a = ap.parse_args()
    if set(a.before) == {"0"}:
        print("no earlier commit to compare with (a new branch): refused, the store's main is never created anew")
        return 1
    if git("cat-file", "-e", f"{a.before}^{{commit}}").returncode != 0:
        print(f"{a.before} is not in this history: a force push or a shallow checkout; refused")
        return 1
    errs = compare(snapshot(a.before), snapshot("HEAD"))
    print(f"against {a.before[:7]}: " + ("everything published is unchanged" if not errs else f"{len(errs)} problems"))
    for e in errs:
        print("  " + e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
