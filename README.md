# S64 CPU
## A Research Proposition for a 64-Trit Balanced-Ternary Computing Architecture

**Project owner:** Md. Azizur Rahman  
**Organization:** SAMARA  
**Version:** v0.07  
**Status:** Research proposition; frozen reference-simulator specification

S64 CPU explores a 64-trit processor architecture based on balanced ternary.

Its arithmetic digit domain is {-1, 0, +1}. Its separate logical-state domain is {0, Q, 1}, representing false, unknown/pending, and true. Conversion between these domains is explicit.

## Release contents

The v0.07 release includes the architecture specification, Python reference simulator, golden test vectors, verification tools, audit report, execution evidence, AI contribution statement, and license texts.

## Documentation

- [Architecture specification](v0.07/S64_v0.07_64-Trit_Specification.md)
- [Verification instructions](v0.07/README_TEST.md)
- [Final audit report](v0.07/FINAL_AUDIT_REPORT.md)
- [AI contribution statement](v0.07/AI_contribution.md)

## Verification

The reference simulator passed all 428 golden test vectors.

Run the verification with:

    cd v0.07
    ./verify.sh

These results verify the software reference model. They do not establish physical hardware implementation, transistor-level feasibility, measured performance, power consumption, or silicon area. Some architectural items remain open, as documented in the specification and audit report.

## Licensing

- Software tools and simulator: GNU AGPL-3.0-or-later.
- Architecture specification, documentation, test vectors, schemas, and reports: CC BY-SA 4.0.

See the license files in `v0.07/LICENSES/`.

## Project distinction

S64 CPU is a balanced-ternary processor architecture research project. It is separate from the SMART 64Bit ID project.

## Maintainer

Md. Azizur Rahman  
SAMARA  
Contact: contact@samara.com.bd
