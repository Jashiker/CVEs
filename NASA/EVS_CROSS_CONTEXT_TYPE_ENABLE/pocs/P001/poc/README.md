# EVS cross-context event-type filtering

Target: calibrated `cfs-7.0.0-core-qemu` AArch64 cFS guest.

## Scenario and invariant

The fault is `EVS_IsFiltered()` in `cfe/modules/evs/fsw/src/cfe_evs_utils.c`: although it receives the target application's `AppDataPtr`, it calls `CFE_EVS_GetTypeEnable()`, which resolves the **current caller's** AppID and reads that application's `EventTypesActive` flags. An event generated for one application must be filtered according to the target application's configuration, not an unrelated caller's configuration.

The guest's normal SB informational event 4 (`v7.0.0`) provides an enabled-state control. Three identical informational events for target APPID 1114114 (`CFE_EVS`) are injected into the SB execution context using the exact binary's `CFE_EVS_SendEventWithAppID` entry and a calibrated format argument. The first two occur while caller CFE_SB has INFORMATION enabled; the third occurs after CFE_SB disables INFORMATION. Target CFE_EVS remains unchanged.

## Prerequisites and execution

- Linux with Python 3, `gdb-multiarch`, and the staged calibrated QEMU assets.
- The replay tree must contain `qemu_runtime.py`, `qemu_assets/`, and this package's parent as working directory.
- Run `python3 poc/poc.py` from the replay tree (or run this file directly from its staged package).

The PoC starts and stops its own QEMU instance on UDP 31834 / GDB 31835. It sends only valid cFS 7 CCSDS frames to configure caller/target event types and uses GDB to invoke the existing cross-context event API in SB's live task context. The GDB session is detached before guest shutdown.

## Observations and predicate

Baseline/control: SB's own event 4 is logged once before and once after the type configuration phases. Both injected event-4 calls in the caller-enabled phase are logged.

Trigger: CFE_SB disables INFORMATION for itself while CFE_EVS remains unchanged. The identical injected event 4 is **not logged**. Calibrated disassembly confirms `CFE_EVS_GetTypeEnable` calls `CFE_ES_GetAppID` and returns `AppDataPtr->EventTypesActive[Index]` from that caller context.

Expected predicate (`validation_bypass`): ordinary control event-4 count == 2 and injected event-4 count == 2 across the three injected calls, with GDB markers `CONTROL_ENABLED`, `INJECT_ENABLED`, and `INJECT_DISABLED`. This proves suppression based solely on caller configuration, not a malformed frame or target disablement. Exit 0 only when all conditions hold.
