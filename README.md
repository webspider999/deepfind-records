# DeepFind records

The issued records of [DeepFind](https://deepfind.com), the library of failed attempts: each one an attempt that failed,
written in the open [Negative Result Record](https://github.com/webspider999/negative-result-record) format 0.1, with a
permanent ID. The first issue (4 December 2026, UTC) is 240 clinical trials stopped early, all from ClinicalTrials.gov;
the second (19 December 2026) adds 183 more, also from ClinicalTrials.gov; the third (20 December 2026) adds the first
records outside medicine, 9 software, machine-learning and numerical-computing dead ends from the Null Registry, a public log
of failed approaches; the fourth (21 December 2026) adds 16 more from the Null Registry, gives 4 of the third issue's records
a second version and withdraws 1, with its reason; the fifth (24 December 2026) adds 23 stopped trials in Alzheimer's
disease, the first records an AI model wrote (below) and the first that can say `unclear`; the sixth and seventh (24
December 2026) add 98 Alzheimer's trials that an AI model wrote from the registry's posted results and, for most, the
published paper, 86 of them trials that ran to a result: the first records here of trials that were not stopped early; the eighth to twelfth (January 2027) add 541 studies published in open-access papers on Alzheimer's
disease, in people, animals and cells, the first records written from papers (source `PubMed Central`), and 37 more trials with posted results,
and give 14 earlier records a next version. `ledger/issued.jsonl` lists every record issued since.

Only issued records are here. Drafts (IDs starting `DF9`) are never published as records: the ledger names the draft each
record came from, to trace it, and a draft ID is never a citation. These are the records issued so far, each after passing
every check DeepFind had when it was issued, not every failed attempt there is: no record of something does not mean it was
never tried. The checks each record passed, as recorded in its ledger line, are those of the day it was issued; problems
found since are in `known-problems.json`.

## Records an AI model wrote

The 23 records of the fifth issue were written one by one by an AI model, Claude Opus 5.6, from each trial's full
ClinicalTrials.gov entry, with its posted results; the earlier trial records were made by DeepFind's mapper, a program with
fixed rules. The 98 records of the sixth and seventh issues were written the same way by the same model, from the entry's
posted results and, where the record links one, the published paper. Each says so in `source.changes` and `extraction`, and the same model read the registry's stop reason
(`stop_reasons_by`). A trial that ran to a result has no stop reason: there the model judged from the result whether it
counts against the claim. Code checked quoted phrases and numbers against the entry and, in the sixth and seventh issues,
the paper; a different model checked each record against the entry and the paper's abstract; and separate AI reviewers that
had not written them read them all. No person has checked them one by one.

## Known problems

Most records count against their claim. In 6 of the fifth issue the answer is `unclear`: the trial never tested the claim,
its reason does not say enough, or its stop and its posted result point different ways. In 22 of the
sixth and seventh issues it is `unclear`, mostly because the trial does not settle it: a pilot, or too small, say. No record that does not count
against its claim (`no`) has been issued yet. Reviews after the first issue found problems in some of the records. `known-problems.json` (also at https://deepfind.com/known-problems.json)
lists the issued records with a known problem, by class: what a reader may get wrong (`says`), how it was found (an exact
scan, a scan whose hits are read before the fix, a person's or blind reader's reading, or DeepFind's model check), and, where the class may make
the record's answer wrong, the answer the format gives if a reading confirms it (`answer_if_confirmed`): the format says
evidence from outside a trial never counts against its claim. Every class is a check on ClinicalTrials.gov records:
209 of the 581 have at least one. For 4 of them the answer is or may be
`unclear`, not the `yes` they carry: 2 in `stop_points_to_the_drugs_development_ended` (a stop reason that sends the reader to the registry's
Detailed Description, which says the drug's development was ended; listed by name after a specialist's reading, 11 Dec
2026), 1 in `efficacy_claim_on_a_safety_only_trial` (an efficacy stop of a trial that registered no outcome
about whether the drug works) and 1 in `pilot_with_no_bar_read_as_failing_its_outcome` (listed by name after DeepFind's
model check). The record itself still says `yes`, which the format's validator works out from the classifier's stop reasons;
each listed record's page and text on deepfind.com say what is known, and its JSON does not. A listed record whose problem
a new version of DeepFind's mapper fixes gets its next version once that version passes every check DeepFind has; a listed
record whose answer a reading confirms is `unclear` gets a new version that says `unclear`, with the reason (Web, 6 Dec 2026). Until then read a listed record
with its problem in mind. A record not listed has no known problem,
which is not proof that it has none; the 24 Null Registry records that stand and the 541 records of published studies are checked by none of the classes, so their not being
listed says nothing about them. A record that leaves a class with a new version the class no longer finds is kept in
`left_with_a_new_version`. A listing found wrong is taken out with its reason and who found it, kept in `withdrawn_listings` (6 Dec 2026: 12
safety-only listings, whose trials registered an efficacy outcome; 3 programme listings matched only through trials
giving no stop reason or through a drug given beside the tested one; 2 operation listings; then 44 programme listings a
blind read with the registry entries open found resting on the trials' own data, 10 listings of posted results the
registry holds no numbers for, and 2 claims that say how their treatments were given), and the check holds every
"listed under … instead" it says. `tools/check_store.py` holds the file to the ledger (every listed ID issued, every class with all its fields,
every count here the file's own), the file is an approved document, and an ID leaves a class only with a new version of
its record or a withdrawal with its reason (`tools/check_history.py`).

A known limit of the first corrections (Web, 6 Dec 2026): in 28 of the 66 version 2s (DF000000001456, 001553, 001650, 001844, 002135, 002232, 004948, 005045, 005530, 006791, 007276, 008246, 008440, 008634, 010962, 012708, 013096, 014357, 015521, 016297, 016782, 017461, 017655, 017752, 018140, 021632, 021826 and 023281) the first line also changed "which an automatic classifier reads as" to "read by a classifier as", and the published reason for the version does not say so. Both wordings say the same: a classifier, not a person, read the stop reason. The ledger's reasons are never edited; the next version of each of these records says it in its reason (DF000000005530, 015521 and 017752 say it in their version 3, 11 Dec 2026). A known limit since 11 Dec 2026 (Web's agreement): 43 issued records still read `Reason given in the registry: "…."` with a second full stop after a quoted reason that already ends in one, which ClinicalTrials.gov mapper 0.13.3 no longer writes. 18 records got their next version for it that day; for the other 43 a new version would also carry changes still held or keep a problem already listed, so each gets the fix with its next real correction. The stop changes no meaning.

## What an ID promises

- `DF` + 12 digits: a running number and two check digits (ISO 7064 MOD 97-10). Every single wrong digit and every swap of
  two neighbouring digits fails the check, as do about 99 of every 100 other mistyped or invented IDs; an ID that passes is
  only well formed, and `ledger/issued.jsonl` says whether it was issued.
- An ID is never reused, never changed and carries no meaning. A correction raises the record's `version`; the version it replaces
  is kept here byte for byte (`versions/<number // 1000>/<ID>/v<N>.json`) and stays readable at its own address,
  `https://deepfind.com/r/<ID>/v<N>`, and `https://deepfind.com/r/<ID>/versions.json` lists every version with why it
  changed. The first corrections were issued on 6 Dec 2026. A withdrawn record keeps its place and says why.
- Each record's address is `https://deepfind.com/r/<ID>` (page), with `.json` for the data and `.txt` for plain text.

## How a record gets here

Every record issued so far was:

1. mapped from its source by DeepFind's pipeline, or, from the fifth issue on, written from its source by an AI model the record
   names (each record's `source.changes` says what was done);
2. passed by the gate: a model (Claude Opus 5.5) read it against its source and found it not misleading;
3. found by none of the pipeline's scans for mistakes found before, and named by no open finding in its gold set;
4. read blind by a separate reader, as a newcomer, as an AI model and as a specialist with the source open, and found `ok`.

The ledger (`ledger/issued.jsonl`), one line per issued ID and version, only ever added to (the check workflow fails a
change that removes or edits a line), says, for every ID and version, which draft it came from, which run, which mapper, the
result of each check above (the gate's `ok`, the scans, the gold set) and the label of the blind read, which DeepFind's
own logs expand. A withdrawal has its own line in `ledger/withdrawn.jsonl` (the ID, the version withdrawn, the date, the
reason, which is the record's own `withdrawal_reason`, and who found the problem); a withdrawn record changes only its
status and gains that reason, and keeps its file and page. `ledger/reserved.json` holds running numbers 1 and 2, the format's two worked examples' IDs, which are
never issued: DeepFind's records of those two studies take ordinary numbers.

## Layout

- `records/<number // 1000, as 7 digits>/<ID>.json`: the current version of each record (running numbers 0 to 999 in
  `records/0000000/`, 1,000 to 1,999 in `records/0000001/`)
- `versions/<number // 1000, as 7 digits>/<ID>/v<N>.json`: every earlier version of a corrected record, as it was issued,
  never edited
- `ledger/issued.jsonl`: one line per issued ID and version, never edited
- `ledger/withdrawn.jsonl`: one line per withdrawn record, never edited
- `ledger/reserved.json`: the two numbers never issued (the format's worked examples' IDs)
- `ledger/runs.json`: each run, of a mapper or of a model that writes records, that issued records: what it read and made, written from the run's own files by the
  step that issues IDs, and how the issued records were chosen (`selection`). For the first run: 51,970 trials read,
  30,321 records made, 1,764 of them counting against their claim; 752 of those passed a model's check, 322 then cleared
  every scan and open finding, and all 322 were read blind by separate agents; 10 read as not ok, and the scans that read
  added or widened found 72 more, so 240 were issued. For the second issue (run 48827860566, mapper 0.13.4): of 388 records held back only by scans of
  wording, 287 cleared every blocking scan once eight wording scans were allowed as known limits (Web, 19 Dec 2026), 257
  passed the model's check, 184 were read as ok blind, and 183 were issued. For the third (run 50638611643, Null Registry
  mapper 0.6): 31 entries read, 31 records made, all counting against their claim; 30 passed the model's check, 23 were read
  as ok blind, 15 were left after the 8 whose first line cuts the middle out of the source's sentence were held, and 9
  after 6 that a reading of each record's page found misleading were held. For the fourth (run 50708505216, Null Registry
  mapper 0.7): 31 entries read, 31 records made, all counting against their claim; 29 passed the model's check, 20 were read
  as ok blind, 4 of those became second versions of records already issued, and the 16 left were issued once a reading of
  each page found none of the 20 wrong or misleading. DF000000043263 was withdrawn: the model's check found its claim
  misleading in its first version and in the version that would have replaced it. For the fifth (run
  alz-written-2026-12-23, Claude Opus 5.6): 26 trial entries read in full, 25 records written (one trial was left out: it
  stopped for deaths, and its posted results show more of them on placebo than on the drug), 23 left once 2 that are not
  about Alzheimer's disease on its own were held; all 23, in their final text, passed the model's check and were read as
  ok. For the sixth (run alz-finished-2026-12-24, Claude Opus 5.6): 78 records written of finished phase 2 and 3
  trials with posted results, 2 held because their paper has a correction DeepFind has not read yet, 76 issued. For the
  seventh (run alz-rest-2026-12-24, the same model): 139 written from the rest of the registry's Alzheimer's trials, 116
  held because their results are only in a published paper, 1 for an unread correction, 22 issued. For the eighth (Claude Opus 5.6 and Opus 5): 615 records written from the full text of open-licence papers,
  561 passed the model's check of each against its paper, and 541 were left after a blind second read of a random 60 and 20 held back. The ninth to twelfth are 37 trials with posted results, written by Claude Opus 5.6. The file is an approved document: a run's lines, or a change to a
  step's words, are approved in the commit that makes them (`--approve-docs`).
- `registry/clinicaltrials-gov.json`: for each ClinicalTrials.gov record, what DeepFind's search and connector read
  beside it from its registry entry: the other names the registry gives the interventions the record names (Nexavar for
  sorafenib), the registry's MeSH headings for its interventions, and the trial's arms as the registry lists them. Each
  word is the registry's; the file says which entries it was read from. It is not part of any record.
- `tools/check_store.py`: the rules every change must keep (run on every push)
- `tools/snapshot.py`: builds the monthly snapshot (below)
- `.zenodo.json` and `CITATION.cff`: how to cite the store, for Zenodo and for GitHub's "Cite this repository"
- `AGENTS.md`: the terms in plain words, for AI agents and the people they work for

## Snapshots

On the first of each month (07:23 UTC) a workflow (`.github/workflows/snapshot.yml`) makes a release named
`snapshot-<YYYY-MM-DD>`, for the last day of the month before (UTC), when anything under `records/` or `ledger/` changed since
the last one and the store's own check passes. It holds every record issued by that day (by its ledger date), each as it stood when the snapshot was cut, as one JSON Lines file (the same data as each
record's own address), its SHA-256, and `manifest.json`: the date, the counts by source, kind, tier, answer, status and
version, the records with a known problem by class, the runs they came from with how their records were chosen, the first
and last ID, and the store's commit; the release's text is `notes.md`. This repository is linked to Zenodo (5 Dec
2026), which archives each release, the repository at its tag, with a DOI of its own, and gives all of them one DOI that
always leads to the newest. The archive holds the record files, from which `python -I tools/snapshot.py --as-of <date>`, run
at the release's tag, rebuilds the JSON Lines file byte for byte, to be checked against the SHA-256. The workflow runs only
while the repository variable `ZENODO_LINKED` is `yes`, so no release is made that Zenodo would not archive. The snapshots are
this repository's Releases named `snapshot-<date>`; the first, `snapshot-2026-12-31`, was made on 1 January 2027. GitHub stops a public repository's schedule after 60 days with no commit; a month with no snapshot can then be
made by hand (Actions, snapshot, Run workflow), and it is named by the last day of the month before, as a scheduled one is.

## Licence

DeepFind's own text in these records (summaries, claims, its readings) is CC BY 4.0: reuse it, including commercially and
for AI training, crediting the record's ID and address. What a record quotes or takes from its source stays under the
source's own terms, given in each record's `source.licence` (ClinicalTrials.gov records carry the registry's terms; the
Null Registry's records are CC0 1.0).
`LICENSE` is CC BY 4.0's full legal text, for the records; the tools in `tools/` are CC0 1.0, whose full legal text is
`tools/LICENSE`.
