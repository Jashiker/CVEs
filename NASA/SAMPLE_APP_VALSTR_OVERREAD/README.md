# SAMPLE_APP DISPLAY_PARAM non-NUL ValStr causes out-of-bounds read

- Vendor: NASA
- Product: Core Flight System (cFS)
- Target: cFS 7.0.0 AArch64/Linux QEMU
- Status: **DYNAMIC_BEHAVIOR_CONFIRMED**
- Severity estimate: low
- CWE: CWE-125 / CWE-200
- Machine PoC record: P001

## Summary

SAMPLE_APP DISPLAY_PARAM non-NUL ValStr causes out-of-bounds read.

## Observed behavior

Trigger emits ValStr=AAAAA\xff\xff while the matched NUL-terminated control emits ValStr=AAAAA.

## Root cause

See `affected_source_excerpt.txt`. The affected source SHA-256 is recorded in `provenance.json`.

## Novelty / duplicate assessment

Potential new technical defect; CVE eligibility uncertain due to sample-app scope and low demonstrated impact.

## PoC artifacts

- `pocs/P001/poc/` — replayable PoC package
- `pocs/P001/poc_record.json` — machine-readable result
- `pocs/P001/replay_records.json` — four fresh replay records
- `pocs/P001/trigger_hex.txt` / `control_hex.txt` — exact frames
- `pocs/P001/run.sh` — runner wrapper
- `affected_source_excerpt.txt` — vulnerable source lines
- `provenance.json` — target, source, campaign, and hash provenance

## Reproduction

The PoC requires Python 3, gdb-multiarch, QEMU, and the calibrated cFS QEMU assets. The large `qemu_assets/` directory is intentionally not committed. Point `QEMU_ASSETS` at a directory containing `manifest.json`, `core-cpu1`, `Image`, `qemu.dtb`, and `rootfs-virt.cpio.gz`:

```sh
QEMU_ASSETS=/path/to/qemu_assets ./pocs/P001/run.sh
```

The script exits 0 only when the declared predicate is observed.
