**Filename:** vector_schema.md
**Owner:** Md. Azizur Rahman
**Created on:** Not recorded
**Last modified:** 2026-12-17
**S64 CPU Version & Revision:** v0.07 — Version 0, Revision 07
**Status:** Test Vector Schema
**License:** CC BY-SA 4.0
**Contact:** contact@samara.com.bd

---

# S64 v0.07 — Golden Vector Schema (test package rev 5)

Status: Produced — not yet verified.

## Encoding conventions
- Word: 64 trits. word[0]=T0 LSB; word[63]=T63 MSB. Trit values {-1,0,+1}.
- A-mode: balanced ternary. S-mode: -1=0(false), 0=Q, +1=1(true).
- Instruction word: 27 trits, word[0]=T0. T0-first field slices:
    OP  = word[0:5]
    RD  = word[5:8]
    RS1 = word[8:11]
    RS2 = word[11:14]
    IMM = word[14:27]
- Codebook patterns stored T0-first; paper patterns MSB-first reversed on storage.
- Register codes: 0-15 GPR; 16 SR; 17 PC; 18 const0; 19 const+1/true;
  20 const-1/false; 21-26 reserved (trap); >26 invalid (trap).
- Opcode IDs 0-18 assigned; any other 5-trit OP pattern is reserved (trap).
- TSTS lane: IMM[0:6], digits {0,+1}, unsigned 0..63; IMM[6:13] zero.
- Addressing: abstract integer; 1 address = 1 64-trit data word; displacement in
  data-word units; EA = base_word_address + displacement; full-word access.
- PC: instruction-word units.
- Branches: abstract form only; machine encoding open.
- Execution status: running, halted, fault_halt.
- Fault codes: 0 none, 1 illegal-instruction, 2 mode, 3 branch, 4 memory.

## Frozen rules (v0.07)
- QALL literal: rd[T0]=+1 iff EVERY trit of rs is Q; otherwise rd[T0]=-1.
- R0 writes are IGNORED; R0 reads all-zero in consuming domain.
- Explicit A/S conversion required for cross-domain ops.
- Faulting instruction commits no architectural change; fault_code set;
  simulator enters fault_halt.
- HALT commits, advances PC by one instruction word, enters halted.
- Reaching end of program (PC >= len(program)) is a NORMAL stop:
  state becomes "halted", fault_code stays 0.
- TNEG preserves SR.C, sets SR.V=0.
- TSTS preserves SR.C, SR.V.
- STT validates source register's actual mode against region data-mode.
- LDT validates destination register's actual mode against region data-mode.

## Defaults / comparison
- Omitted GPR in initial.gprs -> A-mode all-zero.
- A GPR absent from the simulator's actual register map is treated as
  A-mode all-zero for comparison.
- Omitted SR -> 0. Omitted memory -> unmapped.
- Runner builds expected snapshot = initial(with defaults) + expected deltas,
  compares ALL fields: state, pc, fault_code, SR, all 16 GPRs, all memory.

## Vector object
{ id, spec_ref, description, initial{pc,gprs,sr,fault_code,state,memory,regions},
  program[ ... ], expected{state,pc,fault_code,sr,gprs,memory} }
