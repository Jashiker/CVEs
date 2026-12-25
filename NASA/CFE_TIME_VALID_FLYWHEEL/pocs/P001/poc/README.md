# TIME SET_STATE(VALID) leaves published flywheel state set

Prerequisites: Python 3, gdb-multiarch, and the calibrated qemu_runtime.py/core-cpu1/qemu_assets supplied by the replay tree. No external network is used.

Run `python3 poc/poc.py` from the replay parent. The script starts and stops QEMU itself, sends the frames in frames.json, and exits 0 only if a breakpoint at the end of CFE_TIME_SetState observes the stale state immediately after VALID.

The first accepted command is SET_STATE(FLYWHEEL) (MID 0x1805, CC 4, payload 0x0001); the second is SET_STATE(VALID) (payload 0x0000). Source CFE_TIME_SetState sets Forced2Fly=false and ClockSetState=WAS_SET in the VALID branch but leaves ClockFlyState/ServerFlyState unchanged. CFE_TIME_CalculateState therefore derives FLYWHEEL.

Before: ClockSetState=NOT_SET, ClockFlyState=NO_FLY, ServerFlyState=NO_FLY. After FLYWHEEL: WAS_SET/IS_FLY, server IS_FLY, Forced2Fly=true. Immediately after VALID: set=1 fly=1 server=1 forced=0; CalculateState returns FLYWHEEL rather than VALID. A matched FLYWHEEL->INVALID->VALID control clears fly=0, yielding VALID.

Invariant: time-clock-state / time_management coherent state transitions. Predicate: state_change, positive timeout 60000 ms. Runtime-facts-verified GDB breakpoint address is 0x44e854 (CFE_TIME_SetState+140); reference fields are at offsets 6 and 8.
