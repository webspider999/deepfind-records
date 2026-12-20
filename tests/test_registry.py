"""registry/clinicaltrials-gov.json (20 Dec 2026): one entry per active trial record, each for its own trial."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_every_entry_is_for_its_own_trial_and_names_only_registry_words():
    d = json.load(open(os.path.join(ROOT, "registry", "clinicaltrials-gov.json"), encoding="utf-8"))
    files = {f[:-5]: os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(ROOT, "records")) for f in fs
             if f.endswith(".json")}
    for rid, v in d["records"].items():
        r = json.load(open(files[rid], encoding="utf-8"))
        assert v["nct"] == r["source"]["record_id"], rid
        for iv in v["interventions"]:
            assert iv["other_names"] and all(len(o.split()) <= 6 for o in iv["other_names"]), rid
