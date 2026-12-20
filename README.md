# PDPL Gap Checker

An assistant tool that reviews a privacy policy (Arabic or English, plain
text) against a checklist derived from the Saudi **Personal Data Protection
Law (PDPL)** and its Implementing Regulation, then reports likely gaps —
each with the PDPL reference, a severity level, and a recommended action.

> **Disclaimer:** This tool assists a human reviewer. It is **not legal
> advice** and not a substitute for review by a qualified privacy/legal
> professional. Keyword matching can miss wording or flag false gaps; verify
> every finding against the official PDPL text published by SDAIA.

## Why I built this

I work in IT support, and privacy questions kept landing on my desk: is this
policy missing something? Where does PDPL actually require that? Reading a
policy line by line against the law is slow, and I kept checking the same
items — retention, data-subject rights, cross-border transfer, breach
notification.

So I wrote a small script that does the boring first pass for me. It does
not replace a lawyer or a privacy officer. It just points at what looks
missing, with the article reference, so a human can judge.

## How it works

1. You provide the policy as a `.txt` file.
2. The checker runs 16 checks (controller identity, purposes, lawful basis,
   sensitive data, rights, retention, sharing, cross-border transfer,
   security, breach notification, children, cookies, DPO, SDAIA complaints,
   updates…), each mapped to a PDPL article reference.
3. You get a coverage score and a gap table sorted by severity, plus the
   keyword evidence for everything that *was* mentioned.

## Run it

```bash
python3 pdpl_gap_checker.py examples/sample_policy.txt
python3 pdpl_gap_checker.py policy.txt --out reports/report.md
python3 pdpl_gap_checker.py policy.txt --format json
```

No dependencies. Python 3.9+.

## Example output

Running it on the fictional sample policy in `examples/`:

- **Coverage score:** 38% (6/16 checks mentioned)
- **Gaps found:** 10 (6 High, 4 Medium) — including lawful basis,
  data-subject rights, retention, cross-border transfer, and breach
  notification, each with its PDPL reference and a fix recommendation.

Full sample report: [`reports/sample_report.md`](reports/sample_report.md)

## What I learned testing it

- Keyword matching lies if you let it: `endpoint` matched `dpo`, and
  `childhood` matched `child`. English keywords now match whole words only.
- Real files are messy: empty files, BOM markers, and non-UTF-8 text used
  to crash the script. They now fail with a clear message.
- A phrase split across two lines (`to provide / our services`) was missed
  until I normalised whitespace before matching.
- It still does not understand negation. That limitation is documented
  below and tracked as an xfail test, not hidden.

## Results

- First-pass review of a short policy takes **seconds** to run; a careful
  manual read-through of the same document typically takes far longer
  (estimate, not yet benchmarked on real documents).
- Every gap is tied to a PDPL reference so a reviewer can verify and act
  without re-researching the law.

## Limitations

- Keyword-based: paraphrased or implied compliance may be missed, and a
  keyword mention does not prove the clause is legally sufficient.
  Known examples from testing:
  - Negation is not understood: "We do **not** have a data protection
    officer" still counts as DPO coverage.
  - English keywords match whole words only (`endpoint` does not match
    `dpo`), and phrases split across lines are normalised before matching.
  - Generic words are deliberately excluded: "incident" alone does not
    count as breach-notification coverage.
- Article references are pointers for verification, not legal citations to
  rely on in a filing.
- Plain text input only (PDF/Word extraction is on the roadmap).

## Tests

```bash
python3 test_pdpl_gap_checker.py   # or: python3 -m pytest -q
```

Covers whole-word matching, line-split phrases, Arabic keywords, the
sample-policy score, and empty-file handling.

## Roadmap

- [ ] PDF/Word input
- [ ] Excel report export
- [ ] Arabic report output
- [ ] Optional LLM second pass for context-aware findings
- [ ] Web UI (upload → report)

## Data safety

Never commit real company documents or personal data to this repository.
Use fictional examples only. API keys belong in `.env` (git-ignored).
