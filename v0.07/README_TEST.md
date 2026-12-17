**Filename:** README_TEST.md
**Owner:** Md. Azizur Rahman
**Created on:** Not recorded
**Last modified:** 2026-12-17
**S64 CPU Version & Revision:** v0.07 — Version 0, Revision 07
**Status:** Verification Documentation
**License:** CC BY-SA 4.0
**Contact:** contact@samara.com.bd

---

# S64 v0.07 — Test Package (rev 5)

Status: Produced — not yet verified.

## Files
- vector_schema.md
- golden_vectors.json
- s64_sim.py
- run_evidence.py
- verify.sh
- README_TEST.md (this file)

## Requirements
- Ubuntu 20.04 LTS
- Python 3.8+ (python3 --version)

## How to run
1. Put all six files in one directory.
2. chmod +x verify.sh
3. ./verify.sh

## What the output means
- One line per vector: PASS or FAIL, id, spec_ref, step count.
- MISMATCH lines detail any field mismatch.
- evidence/run_<timestamp>.json holds full transcript.
- evidence/run_<timestamp>.log holds the human-readable lines.
- SHA256SUMS covers simulator, runner, vector file, and evidence outputs.
- Nonzero exit code on any failed vector.

## Labels
- Produced — not yet verified: scripts exist, not run.
- Audited — transcript matches spec: only after pasted raw output checked line by line.
- Reviewer-cross-checked: only after reviewer AI confirms.

## Known limitations (frozen v0.07, not defects)
- Branches are abstract (machine target encoding open per §5.1).
- Addressing is abstract integer data-word model.
- QALL literal semantics (every-trit-is-Q).
- R0 writes ignored.
- No physical-validation claim.
