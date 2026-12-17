# AI Contribution Statement — S64 CPU v0.07

**Filename:** AI_contribution.md  
**Owner:** Md. Azizur Rahman  
**Created on:** Not recorded  
**Last modified:** 2026-12-17  
**S64 CPU Version & Revision:** v0.07 — Version 0, Revision 07  
**Status:** AI Contributions  
**License:** CC BY-SA 4.0  
**Contact:** contact@samara.com.bd

---

## 1. Project overview

S64 CPU is a research proposition for a 64-trit balanced-ternary computing architecture.

The architecture, research direction, project decisions, and final responsibility belong to the human project owner, Md. Azizur Rahman.

AI tools were used as assistants during research, specification development, simulator work, technical review, test planning, and documentation.

## 2. AI-assisted contributions

### ChatGPT

ChatGPT assisted with:

- Discussion and organization of the proposed architecture.
- Drafting and revision of specification sections.
- Instruction-set and opcode organization.
- Balanced-ternary arithmetic and three-valued logic explanations.
- Reference-simulator development and review.
- Test-vector planning and generation.
- Documentation, consistency checks, and publication preparation.

### DeepSeek

DeepSeek was used for independent adversarial review and challenge of aspects of the specification, arithmetic rules, simulator behavior, test vectors, and boundary cases.

Its review was treated as technical input, not as automatic approval.

## 3. Verification evidence

The v0.07 publication baseline includes a reference simulator, golden test vectors, verification tooling, and audit evidence.

The recorded verification run reports:

- 428 golden test vectors.
- 428 passing results.
- Zero reported failures or errors.
- Successful verification-script exit.
- Five confirmed SHA-256 checks.

Branch instructions have abstract simulator coverage; this does not establish complete machine instruction-stream encoding or physical implementation conformance.

These tests establish reference-simulator behavior against the documented test suite. They do not establish physical hardware correctness, performance, power consumption, area, or manufacturing feasibility.

## 4. Human responsibility and ownership

The human project owner is responsible for:

- The research proposition and architectural direction.
- Accepting, rejecting, and revising AI-generated suggestions.
- Final specification and publication decisions.
- Accuracy of the published work and its claims.
- Compliance with applicable third-party licenses and attribution requirements.

AI systems are acknowledged as assistance tools, not as the project owner or human author.

## 5. Publication scope

S64 CPU v0.07 is published as a research proposition and reference-simulator specification.

No claim is made that a physical S64 CPU has been fabricated, experimentally validated, or benchmarked.

No electronic circuit diagrams or transistor-level hardware designs are included in this publication.

## 6. Verification principle

AI-generated material was subject to human review and, where applicable, executable tests and independent adversarial review.

Passing simulator tests should not be interpreted as proof of physical implementation feasibility or superiority over binary architectures.
