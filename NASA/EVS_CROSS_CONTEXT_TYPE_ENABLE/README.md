# EVS event-type filtering uses the caller context instead of the target application

- Vendor: NASA
- Product: Core Flight System (cFS)
- Target: cFS 7.0.0 AArch64/Linux QEMU
- Status: **DYNAMIC_BEHAVIOR_CONFIRMED**
- Severity estimate: low
- CWE: CWE-20 / CWE-284
- Machine PoC record: P001

## Summary

EVS_IsFiltered receives the target application AppDataPtr but calls CFE_EVS_GetTypeEnable, which resolves the current caller AppID and reads the caller's EventTypesActive flags. An unrelated caller can therefore control whether a target application event is logged.

## Observed behavior

With target CFE_EVS unchanged, identical event-4 calls are logged while caller CFE_SB has INFORMATION enabled and suppressed after CFE_SB alone disables INFORMATION.

## Root cause

See `affected_source_excerpt.txt`. The affected source SHA-256 is recorded in `provenance.json`.

## Novelty / duplicate assessment

No exact public issue or CVE found during GitHub/nasa-cFE and CVE/VulDB searches.

## PoC artifacts

- `pocs/P001/poc/` — replayable PoC package
- `pocs/P001/poc_record.json` — machine-readable result
- `pocs/P001/replay_records.json` — 3 fresh replay records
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
