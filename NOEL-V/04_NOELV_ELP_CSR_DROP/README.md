# NOELV-ELP-CSR-DROP — NOEL-V stale Zicfilp ELP silently drops M-mode trap-handler CSR writes

- Target: NOEL-V
- Severity estimate: medium
- CWE: CWE-670
- Machine PoC records: P110, P108

## Artifacts

- **P110** (primary): `pocs/P110/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json`, `trigger.srec`, `control.srec`
- **P108** (independent witness): `pocs/P108/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json`, `trigger.srec`, `control.srec`

- `affected_rtl_excerpt.txt`: matching source lines and source-file SHA-256.
- `spec_excerpts.txt`: verbatim local/official specification excerpts with line numbers.
- `provenance.json`: run manifest, model/tool provenance, source hashes.
- `Simulation-only patch: nirq initialization as documented; restored after runs.`

## Reproduction / checking notes

Each `pocs/Pxxx/poc_record.json` contains the runner-issued machine record:
`triggered=True`, `control_ok=True`, trigger/control source, machine words,
expected/observed architectural state, and replay records. `trigger.py` and
`control.py` define `gen() -> list[int]` using the harness `Program()` builder;
`trigger_hex.txt`/`control_hex.txt` are the exact instruction words.

For NOEL-V, the stock design leaves internal `nirq` undriven in GHDL (X
propagation); the provided `patches/noelv_nirq_init.patch` is simulation-only
initialization, not a functional fix, and must be applied only for simulation
and reverted afterwards. The SREC images `trigger.srec`/`control.srec` were
generated with the observed checkpoint register selection and a trap/checkpoint
handler; the GHDL checkpoint postlude emits `Checkpoint <tag> ...` values.

For NEORV32, no DUT patch is required; `neorv32_imem_image_*.vhd` are memory
images generated from the stored instruction words and the standard 3-word
prologue used by the harness. Expected register/trap observations are in
`poc_record.json`.
