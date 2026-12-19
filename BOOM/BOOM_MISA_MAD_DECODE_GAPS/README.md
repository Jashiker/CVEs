# BOOM_MISA_MAD_DECODE_GAPS — BOOM v3 M/A/D extension decode gaps with misa disabled

- Target: BOOM
- Status: **DYNAMIC_BEHAVIOR_CONFIRMED / CONFIG_ONLY_WEAK_SUBMISSION_CANDIDATE**
- Severity estimate: low (configuration-dependent)
- CWE: CWE-703
- Runner: `run_boom_cpu_poc` (config=`misa`)
- Machine PoC records: P001, P002, P003

## Summary

On the verification-only SmallBoomV3MisaConfig emulator (misaWritable=true), clearing the relevant misa extension bit and executing MUL/LR.W/FCVT.S.D does not raise illegal-instruction; a sibling/illegal control traps with mcause=2.

## Observed architectural difference

- P001 M: misa readback x13=0x14012d; trigger x10=15 (MUL executed, x11=3) vs control x10=0xbad, x11=mcause=2.
- P002 A: misa readback x13=0x14112c; trigger x10=0x11223344 (LR.W) vs control x10=0xbad, x11=2 (SC.W trap).
- P003 D: misa readback x13=0x141125 (D=0,F=1); trigger x10=0x3f800000 (FCVT.S.D) vs control x10=0xbad, x11=2 (FCVT.D.S trap).

## Duplicate / specification assessment

- Config-only: stock SmallBoomV3Config has misaWritable=false; these PoCs require the verification-only SmallBoomV3MisaConfig built by scripts/build_boom_misa_emulator.sh (temporary source edits restored after build).
- No exact upstream issue/PR found in riscv-boom/riscv-boom searches (misa, illegal instruction decode, LR.W, FCVT.S.D).
- Submission caveat: privileged spec machine.adoc:88-91 and 280-286 state that disabled/unimplemented extension opcodes become 'reserved, not necessarily illegal'; maintainer confirmation is needed before claiming a CVE. Treat as a weak/hardening candidate.

## PoC artifacts

- **P001** (M extension: MUL executes with misa.M=0): `pocs/P001/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json` — replay: `REPLAY_MATCH tool=run_boom_cpu_poc x10:15/2989 x11:3/2 x13:1311021/1311021`
- **P002** (A extension: LR.W executes with misa.A=0): `pocs/P002/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json` — replay: `REPLAY_MATCH tool=run_boom_cpu_poc x10:287454020/2989 x11:0/2 x13:1315116/1315116`
- **P003** (D extension: FCVT.S.D executes with misa.D=0,F=1): `pocs/P003/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json` — replay: `REPLAY_MATCH tool=run_boom_cpu_poc x10:1065353216/2989 x11:0/2 x13:1315109/1315109`

## Files

- `affected_rtl_excerpt.txt` — relevant RTL lines and source SHA-256
- `spec_excerpts.txt` — relevant RTL/spec corpus excerpts and SHA-256
- `provenance.json` — run metadata, configs, and source experiment paths

## Notes

Each `poc_record.json` is the machine record emitted by the full-core runner (`triggered=true`, `control_ok=true`, expected/observed state); `trigger.py`/`control.py` define `gen() -> list[int]`, and `trigger_hex.txt`/`control_hex.txt` contain the exact program words. This package records verified behavior and disclosure disposition; items marked SPEC_COMPLIANT or DUPLICATE are not submission-ready novel vulnerabilities.
