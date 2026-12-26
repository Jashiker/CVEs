# CI_LAB oversized UDP datagram truncation

## Prerequisites

The clean replay tree contains this package beside the calibrated
`qemu_runtime.py` and `qemu_assets/`. Python 3, `gdb-multiarch`, `timeout`, and
the calibrated QEMU binaries are required. No network access or additional
Python packages are used.

## Execution

```sh
python3 poc/poc.py
```

The script starts a fresh guest, waits for operational readiness, arms passive
GDB breakpoints, sends exactly one 769-byte UDP datagram to guest port 1234,
and shuts QEMU down. Exit 0 is returned only if all declared observations match;
any failure exits nonzero. `observer.gdb` is a support file, not a second
entrypoint.

## Scenario and invariant

The datagram is a valid 8-byte CI_LAB NOOP command (`MID 0x1884`, function code
0, sequence 1, valid secondary-header checksum) followed by 761 zero bytes.
The embedded CCSDS length is 8 while the UDP payload is 769 bytes.
CI_LAB allocates `CI_LAB_PLATFORM_MAX_INGEST` (768) bytes and calls
`OS_SocketRecvFrom` with that capacity. The OSAL/POSIX receive reports only the
768 copied bytes, so the size check accepts the complete-looking prefix without
detecting that one attacker-supplied byte was discarded.

Mission invariant assessment:

- `sb-command-accounting` holds in its strict sense: one accepted command causes
  exactly one CommandCounter increment. However, ingress also counts the
  truncated datagram as a successful packet with no error, exposing a separate
  complete-message validation/accounting gap.
- `sb-single-dispatch` holds for this trigger: exactly one CI_LAB NOOP entry and
  one CommandCounter increment are observed, with no duplicate execution.

The finding is the ingress validation bypass: an oversized UDP datagram is not
reported or classified as malformed when its retained prefix passes validation.

## Before/after observations

On a fresh boot, the observer records CI_LAB state at decode entry (before), at
NOOP handler entry (after ingest accounting but before handler completion), and
on return from `CI_LAB_ReadUpLink` (after). A representative successful replay
observed:

- sender: 769 bytes;
- decode: `SourceSize=768`, header `1884c00100010000`, counters
  `{command_counter: 2, ingest_packets: 3, ingest_errors: 0}`;
- NOOP entry: same header, counters
  `{command_counter: 2, ingest_packets: 4, ingest_errors: 0}`;
- after return: counters
  `{command_counter: 3, ingest_packets: 4, ingest_errors: 0}`.

A matched 8-byte UDP control takes the same decode and dispatch path without
truncation. A 769-byte datagram whose CCSDS header declares size 769 is the matched
rejection control: the 768-byte receive result fails the header/source size
comparison, increments `IngestErrors`, and does not dispatch. The successful predicate therefore isolates
silent truncation acceptance rather than ordinary processing of a valid command.

## Expected predicate

Oracle kind: `validation_bypass`. A 769-byte UDP payload must be reduced to
`SourceSize=768`, accepted with `IngestPackets +1` and no `IngestErrors` change,
and execute exactly one CI_LAB NOOP (`CommandCounter +1`). This is a non-crash
integrity/validation finding, not an out-of-bounds claim.
