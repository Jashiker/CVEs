## NASA

- `NASA/CFE_TIME_VALID_FLYWHEEL` — CFE_TIME_SetState(VALID) leaves flywheel state latched after FLYWHEEL.
- `NASA/SAMPLE_APP_VALSTR_OVERREAD` — SAMPLE_APP DISPLAY_PARAM non-NUL ValStr causes out-of-bounds read.
- `NASA/CI_LAB_TRUNCATED_DATAGRAM` — CI_LAB silently truncates oversized UDP datagrams and accepts the retained prefix (upstream v7.0.0 native black-box PoC).
- `NASA/EVS_CROSS_CONTEXT_TYPE_ENABLE` — EVS event-type filtering uses the caller task context instead of the supplied target AppID, suppressing a real CFE_TBL background completion event (upstream v7.0.0 native black-box PoC).
