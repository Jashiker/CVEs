# NOELV-XRET-SYNC-EXCEPTION — NOEL-V synchronous exception lost when dual-issued with xRET in lane 1

- Target: NOEL-V
- Severity estimate: high
- CWE: CWE-703
- Machine PoC records: P029, P131

## Artifacts

- **P029** (primary: misaligned load + mret): `pocs/P029/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json`, `trigger.srec`, `control.srec`
- **P131** (extension: memory-stage access fault): `pocs/P131/poc_record.json`, `trigger.py`, `control.py`, `trigger_hex.txt`, `control_hex.txt`, `replay_records.json`, `trigger.srec`, `control.srec`

- `affected_rtl_excerpt.txt`: matching source lines and source-file SHA-256.
- `spec_excerpts.txt`: verbatim local/official specification excerpts with line numbers.
- `provenance.json`: run manifest, model/tool provenance, source hashes.
- `Simulation-only patch: initialize internal nirq <= (others => '0') in noelvcore.vhd; stock GHDL otherwise propagates X. The patch was restored after runs; see patches/noelv_nirq_init.patch.`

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
