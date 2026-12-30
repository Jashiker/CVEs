# CI_LAB oversized-datagram PoC

This package builds the real upstream NASA cFS v7.0.0 bundle and runs the
unmodified native pc-linux simulation. It uses only CI_LAB's UDP socket and
captures the resulting cFS event output; it does not use GDB, QEMU, private
assets, or a synthetic application.

## Docker reproduction

    docker build -t chaosark-cfs7-ci-lab-p001 .
    docker run --rm --init --sysctl fs.mqueue.msg_max=128 chaosark-cfs7-ci-lab-p001

The --sysctl fs.mqueue.msg_max=128 option is required by the real cFS sample configuration inside a default Docker namespace; a limit of 10 causes EVS pipe creation to fail. run.sh applies the option automatically.

The exit status is 0 only when all three black-box observations occur:

1. An 8-byte CI_LAB NOOP produces "CI_LAB 5: CI: NOOP command".
2. A 769-byte datagram whose retained CCSDS prefix declares an 8-byte NOOP
   produces a second "CI_LAB 5: CI: NOOP command".
3. A 769-byte datagram whose CCSDS header declares length 769 produces
   "CI_LAB 8: CI: cmd dropped - length mismatch, 769 (hdr) / 768 (packet)".

Observation 3 is external evidence that the fixed 768-byte receive buffer
truncated the datagram. Observation 2 shows that the truncated prefix is still
accepted and executed.

## Local reproduction against a host build

If the upstream build-native tree already exists:

    CFS_BUILD_DIR=/path/to/cfs/build-native ./run.sh --local

poc.py copies exe/cpu1 into a temporary work directory so each run starts from a
fresh /cf tree and does not modify the source build.

Optional deterministic source cache:

If Docker cannot reach GitHub reliably, set CFS_SOURCE_ARCHIVE_URL to an HTTP URL
containing the exact verified upstream v7.0.0 source archive with git metadata,
and set CFS_SOURCE_ARCHIVE_SHA256 to its SHA-256. run.sh forwards both values as
Docker build arguments; build_target.sh still verifies the bundle and every
submodule commit after extraction.
