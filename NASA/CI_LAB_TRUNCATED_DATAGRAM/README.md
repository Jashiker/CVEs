# CI_LAB silently truncates oversized UDP datagrams and accepts the retained prefix

- Vendor: NASA
- Product: Core Flight System (cFS)
- Version: 7.0.0
- Target: upstream nasa/cFS v7.0.0 native pc-linux simulation
- Status: DYNAMIC_BEHAVIOR_CONFIRMED by black-box replay
- Severity estimate: low
- CWE: CWE-20 / CWE-240
- Machine PoC record: P001

## Summary

CI_LAB allocates a fixed 768-byte uplink receive buffer and passes that size to
OS_SocketRecvFrom without checking whether the UDP datagram was truncated.
When a larger datagram is received, the retained prefix is decoded as if it
were the complete packet.

The PoC demonstrates two externally visible consequences on an unmodified
upstream cFS v7.0.0 build:

1. A 769-byte datagram whose retained prefix is a valid 8-byte CI_LAB NOOP is
   accepted and emits CI_LAB event 5.
2. A 769-byte datagram whose CCSDS header declares total length 769 is rejected
   with CI_LAB event 8 stating "769 (hdr) / 768 (packet)", proving that the
   receive path supplied only 768 bytes to the decoder.

No GDB, QEMU image, private asset, or synthetic application is used.

## Root cause

CI_LAB_GetInputBuffer obtains an SB buffer of CI_LAB_PLATFORM_MAX_INGEST bytes
(768 by default). CI_LAB_ReadUpLink calls OS_SocketRecvFrom with that same
buffer size. POSIX recvfrom only reports the number of bytes copied, and
CI_LAB_DecodeInputMessage only rejects when the CCSDS-declared size is greater
than the reported copy length. Neither layer checks whether the original UDP
datagram was larger than the receive buffer.

The exact upstream excerpts and file hashes are in affected_source_excerpt.txt.

## Observed behavior

The following lines were captured from the real core-cpu1 process:

    EVS Port1 ... 66/1/CI_LAB 5: CI: NOOP command. Version 7.0.0.0
    EVS Port1 ... 66/1/CI_LAB 5: CI: NOOP command. Version 7.0.0.0
    EVS Port1 ... 66/1/CI_LAB 8: CI: cmd dropped - length mismatch, 769 (hdr) / 768 (packet)

The first NOOP is the 8-byte control. The second NOOP follows a single
769-byte datagram whose retained 8-byte prefix is a valid NOOP. The length
mismatch event follows the separate 769-byte datagram whose header declares
length 769.

## Impact and limitations

This is an input-integrity and ingress-accounting defect. A sender can cause
CI_LAB to process a retained command prefix from a datagram larger than the
configured maximum while no truncation-specific error is produced. Any valid
command prefix can also be sent in a normal-size datagram, so this report does
not claim authentication bypass, memory corruption, code execution, crashes,
or duplicate command dispatch. Low severity is intentional.

## PoC artifacts

- pocs/P001/Dockerfile - self-contained Ubuntu 22.04 build and reproduction image
- pocs/P001/build_target.sh - clones, verifies, and builds upstream nasa/cFS v7.0.0
- pocs/P001/run.sh - Docker runner, with local-build mode
- pocs/P001/poc/poc.py - black-box UDP PoC
- pocs/P001/poc/frames.json - exact frame bytes and hashes
- pocs/P001/captured_output.txt - raw output from a fresh native replay
- pocs/P001/docker_captured_output.txt - raw output from the verified Docker run
- pocs/P001/docker_verification.json - Docker image ID, command, exit code, and checks
- pocs/P001/poc_record.json - machine-readable result
- pocs/P001/replay_records.json - 5 independent fresh replays
- pocs/P001/poc/README.md - detailed reproduction instructions
- affected_source_excerpt.txt - vulnerable upstream source and hashes
- provenance.json - upstream commits, hashes, and verification scope

## Reproduction

Docker:

    cd pocs/P001
    ./run.sh

The runner applies --sysctl fs.mqueue.msg_max=128 because the default Docker
message-queue limit is too low for the real cFS sample configuration.

Local against an existing upstream build:

    CFS_BUILD_DIR=/path/to/cfs/build-native ./pocs/P001/run.sh --local

The process exits 0 only when the normal NOOP, retained-prefix NOOP, and
external 769-to-768 truncation observations all occur.
