# EVS event filtering uses the caller task context instead of the supplied AppID

- Vendor: NASA
- Product: Core Flight System (cFS)
- Version: 7.0.0
- Target: upstream nasa/cFS v7.0.0 native pc-linux simulation
- Status: DYNAMIC_BEHAVIOR_CONFIRMED by black-box replay and source differential
- Severity estimate: low
- CWE: CWE-670 / CWE-778
- Machine PoC record: P001

## Summary

CFE_EVS_SendEventWithAppID looks up the target application's EVS data from the
supplied AppID. It passes that target AppDataPtr to EVS_IsFiltered. However,
EVS_IsFiltered ignores the supplied pointer for the event-type enable check and
calls CFE_EVS_GetTypeEnable, which resolves the current task's AppID through
CFE_ES_GetAppID.

On a real upstream cFS path, CFE_TBL_DumpRegistryEventHandler runs in the ES
background file-writer task and calls CFE_EVS_SendEventWithAppID with
CFE_TBL_Global.TableTaskAppId. The background task has no application context,
so the event-type lookup returns false even when DEBUG is enabled for CFE_TBL.
The table registry dump completes, but the DEBUG completion event attributed to
CFE_TBL is suppressed.

No GDB, QEMU image, private asset, or synthetic application is used.

## Root cause

The affected chain in upstream v7.0.0 is:

1. CFE_TBL_DumpRegistryEventHandler calls CFE_EVS_SendEventWithAppID for event
   22 (CFE_TBL_WRITE_REG_DUMP_INF_EID), or event 15 when overwriting a dump.
2. CFE_EVS_SendEventWithAppID resolves the CFE_TBL AppDataPtr and passes it to
   EVS_IsFiltered.
3. EVS_IsFiltered ignores that pointer for event-type enable and calls
   CFE_EVS_GetTypeEnable(EventType).
4. CFE_EVS_GetTypeEnable calls CFE_ES_GetAppID in the ES background task,
   obtains an undefined AppID, and returns false.

The exact upstream excerpts and file hashes are in affected_source_excerpt.txt.

## Observed behavior

The black-box sequence uses only CI_LAB UDP input, EVS commands, and CFE_TBL
commands:

1. EVS command 0x1801/FC 5 enables DEBUG for CFE_TBL.
2. CFE_TBL command 0x1804/FC 7 for SCH_LAB.Schedule produces event 18 from the
   CFE_TBL task context, proving CFE_TBL DEBUG logging is enabled.
3. CFE_TBL command 0x1804/FC 6 dumps the registry to /cf/regdump.bin. The file
   completes with 568 bytes and contains the real SAMPLE_APP.ExampleTable,
   TO_LAB.Subscriptions, and SCH_LAB.Schedule records.
4. The same CFE_TBL SEND_REGISTRY command is repeated and emits event 18 again,
   proving CFE_TBL DEBUG logging remains enabled after the dump.
5. No CFE_TBL event 22 or 15 completion event appears for the completed dump.

A temporary differential build changed EVS_IsFiltered to read the supplied
AppDataPtr's EventTypesActive array. The identical external sequence then
produced:

    EVS Port1 ... 66/1/CFE_TBL 22: Successfully dumped Table Registry to '/cf/regdump.bin':Size=568,Entries=128

The temporary change was reverted before recording the final PoC results.
The validated source difference is included as pocs/P001/poc/fix.diff.

## Impact and limitations

The defect causes a real application's DEBUG event to be dropped solely because
the emitting task context is not that application. In this reachable path it
suppresses the completion event for a successful table registry dump, reducing
audit and diagnostic fidelity. This report does not claim memory corruption,
command-authorization bypass, or control-plane impact. Low severity is
intentional.

## PoC artifacts

- pocs/P001/Dockerfile - self-contained Ubuntu 22.04 build and reproduction image
- pocs/P001/build_target.sh - clones, verifies, and builds upstream nasa/cFS v7.0.0
- pocs/P001/run.sh - Docker runner, with local-build mode
- pocs/P001/poc/poc.py - black-box EVS/TBL PoC
- pocs/P001/poc/frames.json - exact command bytes and hashes
- pocs/P001/poc/fix.diff - validated one-function source fix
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

The process exits 0 only when both CFE_TBL DEBUG controls, the completed real
registry dump, and the missing CFE_TBL completion event are all observed.
