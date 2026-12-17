#!/usr/bin/env python3
# Filename: s64_sim.py
# Owner: Md. Azizur Rahman
# Created on: Not recorded
# Last modified: 2026-12-17
# S64 CPU Version & Revision: v0.07 — Version 0, Revision 07
# Status: Reference Simulator
# License: AGPL-3.0-or-later
# Contact: contact@samara.com.bd
#
# S64 v0.07 reference simulator — rev 5.
# Status: Verified against the v0.07 reference test suite (428 vectors).
# Deterministic. No randomness, no timestamps in output.

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

W = 64
REG_SR = 16
REG_PC = 17
REG_CONST0 = 18
REG_CONST_P1 = 19
REG_CONST_M1 = 20
REG_RESERVED_MIN = 21
REG_RESERVED_MAX = 26

OPCODES = {0:"TADD",1:"TSUB",2:"TNEG",3:"TCMP",4:"QNOT",5:"QAND",6:"QOR",7:"QRES",
           8:"QANY",9:"QALL",10:"BAL2STATE",11:"STATE2BAL",12:"TSTS",
           13:"BR3A",14:"BR3Q",15:"LDT",16:"STT",17:"MOVT",18:"HALT"}

FAULT_NONE=0; FAULT_ILLEGAL_INSTRUCTION=1; FAULT_MODE=2; FAULT_BRANCH=3; FAULT_MEMORY=4

def zero_word(): return [0]*W
def all_word(v): return [v]*W

class Fault(Exception):
    def __init__(self, code, spec_ref, detail=""):
        super().__init__(f"fault {code}: {detail}")
        self.code=code; self.spec_ref=spec_ref; self.detail=detail

@dataclass
class Reg: mode: str; trits: List[int]
@dataclass
class SR: S:int=0; C:int=0; V:int=0; P:int=0
@dataclass
class Region: base:int; length:int; mode:str; perms:str
@dataclass
class Machine:
    gprs: Dict[int,Reg]=field(default_factory=dict)
    sr: SR=field(default_factory=SR)
    pc: int=0; fault_code: int=0; state: str="running"
    memory: Dict[int,List[int]]=field(default_factory=dict)
    regions: List[Region]=field(default_factory=list)

    def gpr_read(self, code: int) -> Tuple[str, List[int]]:
        if code == 0: return ("ANY", zero_word())
        r = self.gprs.get(code)
        if r is None: return ("A", zero_word())
        return (r.mode, list(r.trits))

    def gpr_write(self, code: int, mode: str, trits: List[int]):
        if code == 0:
            return
        if REG_RESERVED_MIN <= code <= REG_RESERVED_MAX:
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.2", f"reserved register {code}")
        if code < 1 or code > 15:
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4", f"invalid GPR destination {code}")
        self.gprs[code] = Reg(mode=mode, trits=list(trits))

def const_a(code):
    if code==REG_CONST0: return zero_word()
    if code==REG_CONST_P1: w=zero_word(); w[0]=1; return w
    if code==REG_CONST_M1: w=zero_word(); w[0]=-1; return w
    raise AssertionError

def const_s(code):
    if code==REG_CONST0: return all_word(-1)
    if code==REG_CONST_P1: return all_word(1)
    if code==REG_CONST_M1: return all_word(-1)
    raise AssertionError

def resolve_a_source(m, code):
    if code==0: return zero_word()
    if code in (REG_CONST0,REG_CONST_P1,REG_CONST_M1): return const_a(code)
    if REG_RESERVED_MIN<=code<=REG_RESERVED_MAX:
        raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.2",f"reserved source {code}")
    if code in (REG_SR,REG_PC):
        raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.4",f"non-A source {code}")
    mode,trits = m.gpr_read(code)
    if mode=="ANY": return trits
    if mode!="A": raise Fault(FAULT_MODE,"§3",f"R{code} is S-mode in A context")
    return trits

def resolve_s_source(m, code):
    if code==0: return zero_word()
    if code in (REG_CONST0,REG_CONST_P1,REG_CONST_M1): return const_s(code)
    if REG_RESERVED_MIN<=code<=REG_RESERVED_MAX:
        raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.2",f"reserved source {code}")
    if code in (REG_SR,REG_PC):
        raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.4",f"non-S source {code}")
    mode,trits = m.gpr_read(code)
    if mode=="ANY": return trits
    if mode!="S": raise Fault(FAULT_MODE,"§3",f"R{code} is A-mode in S context")
    return trits

CARRY_TABLE={-3:(0,-1),-2:(1,-1),-1:(-1,0),0:(0,0),1:(1,0),2:(-1,1),3:(0,1)}

def bal_add(a,b):
    res=[0]*W; c=0
    for i in range(W):
        s=a[i]+b[i]+c
        r,c = CARRY_TABLE[s]
        res[i]=r
    return res,c

def bal_neg(a): return [-x for x in a]
def bal_sub(a,b): return bal_add(a, bal_neg(b))

def bal_sign(a):
    for i in range(W-1,-1,-1):
        if a[i]!=0: return 1 if a[i]>0 else -1
    return 0

def bal_range(): return (3**W - 1)//2

def bal_int(a):
    v=0
    for i,t in enumerate(a): v += t*(3**i)
    return v

def overflow_flag(M):
    R=bal_range()
    if M>R: return 1
    if M<-R: return -1
    return 0

def qnot_d(t): return -t
def qand_d(a,b):
    if a==-1 or b==-1: return -1
    if a==1 and b==1: return 1
    return 0
def qor_d(a,b):
    if a==1 or b==1: return 1
    if a==-1 and b==-1: return -1
    return 0
def qres_d(a,r): return r if a==0 else a

def bal2state_digit(t): return t
def state2bal_digit(t): return t

def region_for(m, addr):
    for r in m.regions:
        if r.base <= addr < r.base + r.length: return r
    return None

def load_word(m, addr, need_mode):
    if addr<0: raise Fault(FAULT_MEMORY,"§7.1",f"negative EA {addr}")
    r = region_for(m, addr)
    if r is None: raise Fault(FAULT_MEMORY,"§7.2",f"unmapped {addr}")
    if "r" not in r.perms: raise Fault(FAULT_MEMORY,"§7.2",f"no read {addr}")
    if r.mode != need_mode: raise Fault(FAULT_MODE,"§7.2",f"region mode {r.mode} != dest {need_mode}")
    return list(m.memory.get(addr, zero_word()))

def store_word(m, addr, src_mode, trits):
    if addr<0: raise Fault(FAULT_MEMORY,"§7.1",f"negative EA {addr}")
    r = region_for(m, addr)
    if r is None: raise Fault(FAULT_MEMORY,"§7.2",f"unmapped {addr}")
    if "w" not in r.perms: raise Fault(FAULT_MEMORY,"§7.2",f"no write {addr}")
    if r.mode != src_mode: raise Fault(FAULT_MODE,"§7.2",f"region mode {r.mode} != src {src_mode}")
    m.memory[addr] = list(trits)

OPCODE_PATTERNS = {
    0:[0,0,0,0,0], 1:[1,0,0,0,0], 2:[-1,0,0,0,0], 3:[0,1,0,0,0],
    4:[1,1,0,0,0], 5:[-1,1,0,0,0], 6:[0,-1,0,0,0], 7:[1,-1,0,0,0],
    8:[-1,-1,0,0,0], 9:[0,0,1,0,0], 10:[1,0,1,0,0], 11:[-1,0,1,0,0],
    12:[0,1,1,0,0], 13:[1,1,1,0,0], 14:[-1,1,1,0,0], 15:[0,-1,1,0,0],
    16:[1,-1,1,0,0], 17:[-1,-1,1,0,0], 18:[0,0,-1,0,0]
}
REG_PATTERNS = {
    0:[0,0,0], 1:[1,0,0], 2:[-1,0,0], 3:[0,1,0], 4:[1,1,0], 5:[-1,1,0],
    6:[0,-1,0], 7:[1,-1,0], 8:[-1,-1,0], 9:[0,0,1], 10:[1,0,1], 11:[-1,0,1],
    12:[0,1,1], 13:[1,1,1], 14:[-1,1,1], 15:[0,-1,1], 16:[1,-1,1], 17:[-1,-1,1],
    18:[0,0,-1], 19:[1,0,-1], 20:[-1,0,-1], 21:[0,1,-1], 22:[1,1,-1], 23:[-1,1,-1],
    24:[0,-1,-1], 25:[1,-1,-1], 26:[-1,-1,-1]
}

def lookup_opcode(pat):
    for k,v in OPCODE_PATTERNS.items():
        if v==pat: return k
    raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.3",f"reserved opcode {pat}")

def decode_reg(pat):
    for k,v in REG_PATTERNS.items():
        if v==pat: return k
    raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.2",f"bad reg pattern {pat}")

def decode_lane(imm):
    if len(imm)!=13: raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.5","imm not 13")
    lane=imm[0:6]; reserved=imm[6:13]
    for t in lane:
        if t not in (0,1): raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.5",f"lane trit {t}")
    for t in reserved:
        if t!=0: raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.5","reserved imm nonzero")
    val=0
    for i,t in enumerate(lane): val += t*(2**i)
    if val>63: raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.5",f"lane {val}>63")
    return val

def decode_disp(imm):
    if len(imm)!=13: raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.1","imm not 13")
    v=0
    for i,t in enumerate(imm): v += t*(3**i)
    return v

def decode_word(word):
    if len(word)!=27: raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.1","word not 27")
    op = lookup_opcode(word[0:5])
    rd = decode_reg(word[5:8])
    rs1 = decode_reg(word[8:11])
    rs2 = decode_reg(word[11:14])
    imm = word[14:27]
    return op, rd, rs1, rs2, imm

def execute_abstract_branch(m, inst, program_len):
    op = inst["op"]
    src = inst["source"]
    targets = inst["targets"]

    if not isinstance(targets, list) or len(targets) != 3:
        raise Fault(FAULT_BRANCH, "§5.1", "need 3 targets")

    if op == "BR3A":
        if src["type"] == "gpr":
            a = resolve_a_source(m, src["reg"])
            s = bal_sign(a)
        elif src["type"] == "sr":
            s = m.sr.S
        else:
            raise Fault(FAULT_BRANCH, "§5.1", "bad BR3A source")
        target = targets[0] if s < 0 else (targets[1] if s == 0 else targets[2])

    elif op == "BR3Q":
        if src["type"] == "gpr":
            a = resolve_s_source(m, src["reg"])
            val = a[0]
        elif src["type"] == "lane":
            a = resolve_s_source(m, src["reg"])
            lane = src["lane"]
            if type(lane) is not int or not (0 <= lane < W):
                raise Fault(FAULT_BRANCH, "§5.1", "lane out of range")
            val = a[lane]
        elif src["type"] == "sr":
            val = m.sr.P
        else:
            raise Fault(FAULT_BRANCH, "§5.1", "bad BR3Q source")
        target = targets[0] if val == -1 else (targets[1] if val == 0 else targets[2])

    else:
        raise Fault(FAULT_BRANCH, "§5.1", f"unknown branch {op}")

    if type(target) is not int or not (0 <= target < program_len):
        raise Fault(FAULT_BRANCH, "§5.1", "selected branch target out of range")

    m.pc = target

ZERO_FIELDS = {
    "TADD": ("imm",), "TSUB": ("imm",), "TNEG": ("rs2", "imm"),
    "TCMP": ("imm",), "QNOT": ("rs2", "imm"), "QAND": ("imm",),
    "QOR": ("imm",), "QRES": ("imm",), "QANY": ("rs2", "imm"),
    "QALL": ("rs2", "imm"), "BAL2STATE": ("rs2", "imm"),
    "STATE2BAL": ("rs2", "imm"), "TSTS": ("rd", "rs2"),
    "LDT": ("rs2",), "STT": ("rd",), "MOVT": ("rs2", "imm"),
    "HALT": ("rd", "rs1", "rs2", "imm"),
}

def check_zero_fields(op, rd, rs1, rs2, imm):
    vals = {"rd": rd, "rs1": rs1, "rs2": rs2, "imm": imm}
    for name in ZERO_FIELDS.get(op, ()):
        v = vals[name]
        if isinstance(v, list):
            if any(t != 0 for t in v):
                raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4",
                            f"{op} reserved field {name} must be zero")
        elif v != 0:
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4",
                        f"{op} reserved field {name} must be zero")

def execute_instr(m, inst):
    op = inst.get("op")
    rd = inst.get("rd", 0); rs1 = inst.get("rs1", 0); rs2 = inst.get("rs2", 0)
    imm = inst.get("imm", [0]*13)
    check_zero_fields(op, rd, rs1, rs2, imm)
    if op == "HALT":
        m.pc += 1
        m.state = "halted"
        return

    if op == "TADD":
        a=resolve_a_source(m,rs1); b=resolve_a_source(m,rs2)
        res,carry=bal_add(a,b); M=bal_int(a)+bal_int(b)
        m.gpr_write(rd,"A",res); m.sr.S=bal_sign(res); m.sr.C=carry; m.sr.V=overflow_flag(M)
        m.pc+=1; return
    if op == "TSUB":
        a=resolve_a_source(m,rs1); b=resolve_a_source(m,rs2)
        res,carry=bal_sub(a,b); M=bal_int(a)-bal_int(b)
        m.gpr_write(rd,"A",res); m.sr.S=bal_sign(res); m.sr.C=carry; m.sr.V=overflow_flag(M)
        m.pc+=1; return
    if op == "TNEG":
        a=resolve_a_source(m,rs1); res=bal_neg(a)
        m.gpr_write(rd,"A",res); m.sr.S=bal_sign(res); m.sr.V=0
        m.pc+=1; return
    if op == "TCMP":
        a=resolve_a_source(m,rs1); b=resolve_a_source(m,rs2)
        M=bal_int(a)-bal_int(b)
        sign = -1 if M<0 else (1 if M>0 else 0)
        w=zero_word(); w[0]=sign
        _,carry=bal_sub(a,b)
        m.gpr_write(rd,"A",w); m.sr.S=sign; m.sr.V=overflow_flag(M); m.sr.C=carry
        m.pc+=1; return
    if op == "QNOT":
        a=resolve_s_source(m,rs1); res=[qnot_d(x) for x in a]
        m.gpr_write(rd,"S",res); m.pc+=1; return
    if op == "QAND":
        a=resolve_s_source(m,rs1); b=resolve_s_source(m,rs2)
        res=[qand_d(x,y) for x,y in zip(a,b)]
        m.gpr_write(rd,"S",res); m.pc+=1; return
    if op == "QOR":
        a=resolve_s_source(m,rs1); b=resolve_s_source(m,rs2)
        res=[qor_d(x,y) for x,y in zip(a,b)]
        m.gpr_write(rd,"S",res); m.pc+=1; return
    if op == "QRES":
        a=resolve_s_source(m,rs1); r=resolve_s_source(m,rs2)
        res=[qres_d(x,y) for x,y in zip(a,r)]
        m.gpr_write(rd,"S",res); m.pc+=1; return
    if op == "QANY":
        a=resolve_s_source(m,rs1)
        any_q=any(x==0 for x in a)
        w=zero_word(); w[0]=1 if any_q else -1
        m.gpr_write(rd,"S",w); m.sr.P=w[0]; m.pc+=1; return
    if op == "QALL":
        a=resolve_s_source(m,rs1)
        all_q=all(x==0 for x in a)
        w=zero_word(); w[0]=1 if all_q else -1
        m.gpr_write(rd,"S",w); m.sr.P=w[0]; m.pc+=1; return
    if op == "BAL2STATE":
        a=resolve_a_source(m,rs1)
        m.gpr_write(rd,"S",list(a)); m.pc+=1; return
    if op == "STATE2BAL":
        a=resolve_s_source(m,rs1)
        m.gpr_write(rd,"A",list(a)); m.pc+=1; return
    if op == "TSTS":
        lane = decode_lane(imm)

        # Legal sources: GPRs 0..15 and immutable constants 18..20.
        if not (0 <= rs1 <= 15 or 18 <= rs1 <= 20):
            raise Fault(
                FAULT_ILLEGAL_INSTRUCTION,
                "§6.5",
                "TSTS source is disallowed or reserved"
            )

        if rs1 in (18, 19, 20):
            # Constants have no mode tag. The abstract simulator
            # requires an explicit source_mode for TSTS.
            mode = inst.get("source_mode")
            if mode not in ("A", "S"):
                raise Fault(
                    FAULT_ILLEGAL_INSTRUCTION,
                    "§3A/§6.5",
                    "TSTS constant source requires source_mode A or S"
                )

            if mode == "A":
                trits = [0] * W
                if rs1 == 19:
                    trits[0] = 1
                elif rs1 == 20:
                    trits[0] = -1
            else:
                state_value = {
                    18: -1,  # false
                    19:  1,  # true
                    20: -1   # false
                }[rs1]
                trits = [state_value] * W
        else:
            mode, trits = m.gpr_read(rs1)
            if mode == "ANY":
                mode = "A"

        t = trits[lane]
        if mode == "A":
            m.sr.S = t
            m.sr.P = bal2state_digit(t)
        else:
            m.sr.P = t
            m.sr.S = state2bal_digit(t)

        m.pc += 1
        return
    if op == "LDT":
        if not (0 <= rd <= 15):
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4",
                        "LDT destination must be a GPR")
        if not (0 <= rs1 <= 15):
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4",
                        "LDT base must be a GPR")

        base = resolve_a_source(m, rs1)
        disp = decode_disp(imm)
        ea = bal_int(base) + disp
        dest_mode = "A" if rd == 0 else m.gpr_read(rd)[0]
        if dest_mode == "ANY":
            dest_mode = "A"
        word = load_word(m, ea, dest_mode)
        m.gpr_write(rd, dest_mode, word)
        m.pc += 1
        return
    if op == "STT":
        if not (0 <= rs2 <= 15):
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4",
                        "STT base must be a GPR")

        if not (0 <= rs1 <= 15):
            raise Fault(FAULT_ILLEGAL_INSTRUCTION, "§6.4",
                        "STT source must be a GPR")
        src_mode = "A" if rs1 == 0 else m.gpr_read(rs1)[0]
        if src_mode == "ANY":
            src_mode = "A"
        if src_mode == "A":
            a = resolve_a_source(m, rs1)
        else:
            a = resolve_s_source(m, rs1)

        base = resolve_a_source(m, rs2)
        disp = decode_disp(imm)
        ea = bal_int(base) + disp
        store_word(m, ea, src_mode, a)
        m.pc += 1
        return
    if op == "MOVT":
        # Legal destinations are GPRs 0..15.
        # Legal sources are GPRs 0..15 and constants 18..20.
        if not (0 <= rd <= 15):
            raise Fault(
                FAULT_ILLEGAL_INSTRUCTION,
                "§6.4",
                "MOVT destination must be a GPR"
            )

        if not (0 <= rs1 <= 15 or 18 <= rs1 <= 20):
            raise Fault(
                FAULT_ILLEGAL_INSTRUCTION,
                "§6.4",
                "MOVT source is disallowed or reserved"
            )

        # Validate source reads even when destination is R0.
        if rs1 in (18, 19, 20):
            src_mode = "CONSTANT"
            src_trits = None
        else:
            src_mode, src_trits = m.gpr_read(rs1)

        # R0 discards writes and has no mode tag.
        if rd == 0:
            m.pc += 1
            return

        dest_mode, _ = m.gpr_read(rd)
        if dest_mode == "ANY":
            dest_mode = "A"

        if src_mode == "CONSTANT":
            # Constants are interpreted in the destination domain.
            if dest_mode == "A":
                trits = [0] * W
                if rs1 == 19:
                    trits[0] = 1
                elif rs1 == 20:
                    trits[0] = -1
            else:
                if rs1 == 19:
                    trits = [1] * W
                else:
                    trits = [-1] * W
        elif src_mode == "ANY":
            # R0 supplies zero in the destination domain.
            trits = [0] * W
        elif src_mode != dest_mode:
            raise Fault(
                FAULT_MODE,
                "§6.4",
                "MOVT source and destination modes differ"
            )
        else:
            trits = list(src_trits)

        m.gpr_write(rd, dest_mode, trits)
        m.pc += 1
        return
    raise Fault(FAULT_ILLEGAL_INSTRUCTION,"§6.3",f"unknown op {op}")

def validate_initial_state(m, program_len):
    if isinstance(m.pc, bool) or not isinstance(m.pc, int) or m.pc < 0 or m.pc >= program_len:
        raise ValueError("invalid initial PC: %r" % (m.pc,))
    for i, r in enumerate(m.regions):
        if not isinstance(r.base, int) or r.base < 0:
            raise ValueError("invalid region %d base: %r" % (i, r.base))
        if not isinstance(r.length, int) or r.length <= 0:
            raise ValueError("invalid region %d length: %r" % (i, r.length))
        if r.mode not in ("A", "S"):
            raise ValueError("invalid region %d mode: %r" % (i, r.mode))
        if any(ch not in "rwx" for ch in r.perms):
            raise ValueError("invalid region %d perms: %r" % (i, r.perms))
    rs = sorted(m.regions, key=lambda x: (x.base, x.length))
    for a, b in zip(rs, rs[1:]):
        if a.base + a.length > b.base:
            raise ValueError("overlapping regions: %r and %r" % (a, b))

def step(m, program):
    if m.state!="running": return
    if m.pc<0 or m.pc>=len(program):
        # reaching end of program is a NORMAL stop, not a fault
        m.state="halted"
        return
    inst=program[m.pc]
    try:
        if inst.get("kind")=="abstract_branch":
            execute_abstract_branch(m, inst, len(program)); return
        if inst.get("kind")=="word":
            op,rd,rs1,rs2,imm=decode_word(inst["trits"])
            name=OPCODES[op]
            execute_instr(m,{"op":name,"rd":rd,"rs1":rs1,"rs2":rs2,"imm":imm})
            return
        execute_instr(m,inst)
    except Fault as f:
        m.fault_code=f.code; m.state="fault_halt"; return
