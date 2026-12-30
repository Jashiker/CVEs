# EVS caller-context filtering PoC

This package builds the real upstream NASA cFS v7.0.0 bundle and runs the
unmodified native pc-linux simulation. It uses only the real CI_LAB uplink,
CFE_EVS commands, and CFE_TBL commands. It does not use GDB, QEMU, private
assets, or a synthetic application.

## Docker reproduction

    docker build -t chaosark-cfs7-evs-context-p001 .
    docker run --rm --init --sysctl fs.mqueue.msg_max=128 chaosark-cfs7-evs-context-p001

The --sysctl fs.mqueue.msg_max=128 option is required by the real cFS sample configuration inside a default Docker namespace; a limit of 10 causes EVS pipe creation to fail. run.sh applies the option automatically.

The PoC performs this real external sequence:

1. Enables DEBUG event-type logging for CFE_TBL through the EVS command interface.
2. Sends CFE_TBL SEND_REGISTRY for SCH_LAB.Schedule and observes CFE_TBL event
   18. This proves that CFE_TBL DEBUG events work when executed in the CFE_TBL
   task context.
3. Sends CFE_TBL DUMP_REGISTRY for /cf/regdump.bin and waits until the dump file
   contains the real SAMPLE_APP, TO_LAB, and SCH_LAB table records.
4. Repeats the CFE_TBL SEND_REGISTRY control to prove CFE_TBL DEBUG logging still
   works after the dump has completed.

In the vulnerable build, the completion event expected from the ES background
file-writer callback, CFE_TBL event 22 (or 15 when overwriting), is absent even
though the same CFE_TBL event type is enabled and the registry dump completed.
The callback calls CFE_EVS_SendEventWithAppID with the CFE_TBL AppID, but
EVS_IsFiltered ignores the target AppDataPtr and calls CFE_EVS_GetTypeEnable,
which resolves the background task's empty application context.

## Local reproduction against a host build

    CFS_BUILD_DIR=/path/to/cfs/build-native ./run.sh --local

The test copies exe/cpu1 to a temporary work directory, so /cf is clean for
every run.

Optional deterministic source cache:

If Docker cannot reach GitHub reliably, set CFS_SOURCE_ARCHIVE_URL to an HTTP URL
containing the exact verified upstream v7.0.0 source archive with git metadata,
and set CFS_SOURCE_ARCHIVE_SHA256 to its SHA-256. run.sh forwards both values as
Docker build arguments; build_target.sh still verifies the bundle and every
submodule commit after extraction.
