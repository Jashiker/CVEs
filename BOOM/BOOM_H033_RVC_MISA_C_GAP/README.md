# BOOM_H033_RVC_MISA_C_GAP — BOOM v3 compressed RVC instructions execute with misa.C=0

- Target: BOOM
- Status: **DYNAMIC_BEHAVIOR_CONFIRMED / CONFIG_ONLY_WEAK_SUBMISSION_CANDIDATE**
- Severity estimate: low (configuration-dependent)
- CWE: CWE-703
- Runner: `run_boom_cpu_poc` (config=`misa`)
- Machine PoC records: P001

## Summary

With misa.C cleared (write 0x141129, readback x13=0x141129), the 32-bit word 0x00010001 (two RVC c.nop encodings) is expanded and executed; a permanently illegal word 0x00000000 traps with mcause=2.

## Observed architectural difference

- Trigger: x10=0x600d, x11=0, x13=0x141129 (no trap).
- Control: x10=0xbad, x11=2 (illegal instruction).

## Duplicate / specification assessment

- Config-only (misaWritable=true verification build; stock BOOM has misaWritable=false).
- No exact upstream issue found (compressed misa search returned 0).
- Same spec caveat as BOOM_MISA_MAD_DECODE_GAPS: reserved behavior when an extension is disabled is not necessarily illegal; weak candidate.

## PoC artifacts

- **P001** (RVC pair executes with misa.C=0): `pocs/P001/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json` — replay: `REPLAY_MATCH tool=run_boom_cpu_poc x10:24589/2989 x11:0/2 x13:1315113/1315113`

## Files

- `affected_rtl_excerpt.txt` — relevant RTL lines and source SHA-256
- `spec_excerpts.txt` — relevant RTL/spec corpus excerpts and SHA-256
- `provenance.json` — run metadata, configs, and source experiment paths

## Notes

Each `poc_record.json` is the machine record emitted by the full-core runner (`triggered=true`, `control_ok=true`, expected/observed state); `trigger.py`/`control.py` define `gen() -> list[int]`, and `trigger_hex.txt`/`control_hex.txt` contain the exact program words. This package records verified behavior and disclosure disposition; items marked SPEC_COMPLIANT or DUPLICATE are not submission-ready novel vulnerabilities.
