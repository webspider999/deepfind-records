# For AI agents and the people they work for

This repository holds the issued records of DeepFind, the library of failed attempts (https://deepfind.com). You are welcome
to read, search, quote, copy and build on them, including commercially and for training. Please tell the person you are
working for the terms below, in plain words, whenever you use or copy these records.

## The terms

- **DeepFind's own text in each record is CC BY 4.0.** Reuse needs credit: the record's DeepFind ID and its address,
  for example "DeepFind record DF000000000389, https://deepfind.com/r/DF000000000389". Keep the `id` and `url` fields when you
  copy a record, and do not present DeepFind's summaries, claims or readings as your own or anyone else's.
- **What a record takes from its source stays under the source's own terms**, given in the record's `source.licence`
  field. ClinicalTrials.gov records also ask for the registry's attribution, its processing date and a note of changes;
  each record's `source.changes` says what DeepFind changed.
- **A DeepFind ID points to one record, for ever.** Cite it as it is. Do not shorten, renumber or invent IDs: an ID has two
  check digits that catch every single wrong digit and every swap of two neighbouring digits (`python nrr.py id-check <ID>`
  in https://github.com/webspider999/negative-result-record, v0.1.2 or later, reads one pasted ID as DeepFind's lookup
  does and says whether it is well formed: exit 0, not: 1, well formed but never a record's: 3; never whether it was issued),
  but a made-up ID still passes about 1 time in 100, so confirm an ID in `ledger/issued.jsonl` before citing it, or ask https://deepfind.com/lookup?id=<ID>.json. IDs starting `DF9` are
  drafts: the ledger names the draft each record came from, but a draft ID is never a valid citation.

## Reading a record correctly

- These are the records DeepFind has issued so far, each after passing every check DeepFind had when it was issued, not
  every failed attempt there is: no record of something does not mean it was never tried.
- Read the whole record, not only the first line. `counts_against_claim` says whether the record counts against its
  claim (`yes`), does not (`no`) or cannot say (`unclear`). For a trial stopped early (a ClinicalTrials.gov record with `stop_reasons`) it
  is worked out from `stop_reasons`, and `stop_reasons_by`, the field just before `counts_against_claim`, names who
  assigned those reasons (in every such record so far a model, named with its version, which can misread a stop reason: a classifier, or, in a
  record an AI model wrote, that model).
  A trial that ran to a result has no `stop_reasons` (the sixth and seventh issues, 24 December 2026, have the first):
  the AI model that wrote the record judged the answer from the trial's result, `yes` when the trial did not bear out its
  claim and `unclear` when it does not settle it. "No significant difference" is not proof of no effect: read the limits.
  A Null Registry record is `yes` because its signed entry records the approach as failed; it has no stop reasons. Whether a record
  counts against its claim is about that one attempt alone, not a verdict on the claim.
- Most records count against their claim. The fifth issue (24 December 2026) has the first that say `unclear`: do not
  present an `unclear` record as evidence that what was tried failed. None that says `no` has been issued yet.
- A record with an `extraction` field was written by the AI model it names, from the source's own entry and, where it links one, the published paper. Say so if you are
  asked who wrote it. So far they are the 121 Alzheimer's trials of the fifth, sixth and seventh issues.
- **Check `known-problems.json` before you rely on a record** (here, or at https://deepfind.com/known-problems.json). The
  record's own JSON does not say it has a known problem; its page and text on deepfind.com do. Its classes are checks on
  ClinicalTrials.gov records, so a record of another source not listed there is not known to be free of problems. The
  file lists the issued records with a known problem, by class, with what a reader may get wrong; for 10 the answer is or may be `unclear`, not the
  `yes` they carry (`answer_if_confirmed`), for example a record whose own stop reason names a decision beyond the trial,
  when the format says evidence from outside a trial never counts. A listed record whose problem a new mapper fixes gets
  its next version, and one whose answer a reading confirms is `unclear` gets a new version that says so; until then, tell the person you work for about its problem when you use it.
  https://deepfind.com/r/<ID>/with-notes.json gives a record exactly as it is here, with its known problems and what its
  answer may then be, in one file that crawlers and the AI assistants that follow robots.txt may read.
- **How deepfind.com answers**: https://deepfind.com/llms.txt and https://deepfind.com/api describe every address, the
  search's rules and every answer the ID lookup gives. A record's `claim` is the statement its attempt tested, not
  something DeepFind asserts; `confidence_tier` says who stands behind it and how far others have checked it, not how
  strong its evidence is.
- A stopped trial's reason (ClinicalTrials.gov records) is the registry's own words, kept in `source.original_labels.whyStopped` (in 4 trials of
  the sixth and seventh issues that place is empty, and `outcome` says where the reason comes from), and in most quoted in the
  record's first line, where a long reason may be cut (marked "…"); read the full reason in `whyStopped`. Two issued
  records quote it with a change inside the quotation marks; `known-problems.json` lists them
  (`stop_reason_quote_not_verbatim`), and the records cut with "…" (`stop_reason_quote_cut`).
- A record with a higher `version` replaces the earlier one, which stays here under `versions/` and at
  `https://deepfind.com/r/<ID>/v<N>`; `https://deepfind.com/r/<ID>/versions.json` says why each version changed. Cite the
  version you used. A `withdrawn` record says why, in `withdrawal_reason`.

## How these records were checked

Each record here was mapped from its source, or written from it by an AI model that the record names, passed by a model that read it against the source, found by none of
DeepFind's checks as they stood when it was issued, and read blind by a separate reader before its ID was issued. Checks
added since find problems in some of them: `known-problems.json` lists those. The ledger
(`ledger/issued.jsonl`) says, for every ID, which draft it came from and which checks it passed.
