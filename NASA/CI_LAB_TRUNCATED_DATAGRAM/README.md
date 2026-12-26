# CI_LAB silently truncates oversized UDP datagrams and accepts the retained prefix

- Vendor: NASA
- Product: Core Flight System (cFS)
- Target: cFS 7.0.0 AArch64/Linux QEMU
- Status: **DYNAMIC_BEHAVIOR_CONFIRMED**
- Severity estimate: medium
- CWE: CWE-20 / CWE-240
- Machine PoC record: P001

## Summary

CI_LAB_ReadUpLink passes a fixed 768-byte buffer to OS_SocketRecvFrom without oversized-datagram detection. A 769-byte UDP datagram is silently truncated to 768 bytes; its valid 8-byte NOOP prefix is accepted and executed while ingress accounting records success rather than truncation.

## Observed behavior

A 769-byte UDP datagram is reduced to SourceSize=768, accepted with IngestPackets +1 and no IngestErrors change, and executes exactly one CI_LAB NOOP (CommandCounter +1).

## Root cause

See `affected_source_excerpt.txt`. The affected source SHA-256 is recorded in `provenance.json`.

## Novelty / duplicate assessment

No exact public issue or CVE found during GitHub/nasa-cFS and CVE/VulDB searches.

## PoC artifacts

- `pocs/P001/poc/` — replayable PoC package
- `pocs/P001/poc_record.json` — machine-readable result
- `pocs/P001/replay_records.json` — 6 fresh replay records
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
