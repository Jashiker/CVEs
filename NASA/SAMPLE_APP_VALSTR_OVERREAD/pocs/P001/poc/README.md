# SAMPLE_APP DISPLAY_PARAM nonterminated-string over-read

Prerequisites: Python 3, the calibrated `qemu_runtime.py` and `qemu_assets/` staged in this package's parent directory.

Run: `python3 poc/poc.py`. The PoC starts/stops QEMU itself and exits 0 only if the predicate is observed.

Frames use MID 0x1882, FC 3, sequence 0, exact 24-byte command size and valid checksums. The first frame is a matched NUL-terminated control; the second changes only ValStr's first NUL to 0xff. All ten ValStr bytes are nonzero. The 0x1982 MID in the initial hypothesis is not subscribed by SAMPLE_APP; runtime disassembly established 0x1882 and an expected size of 24.

Source sink: `apps/sample_app/fsw/src/sample_app_cmds.c:157-158` passes the fixed 10-byte array to `%s`. Dispatch validates only exact command length.

Before: control event is `SAMPLE_APP: ValU32=1094795585, ValI16=16705, ValStr=AAAAA`. After trigger: `ValStr=AAAAA\xff\xff`, including the two 0xff bytes from the following padding bytes beyond the ValStr field. This demonstrates an in-array/subobject over-read and output disclosure; no crash is claimed.

Invariant assessment: payload strings are expected to remain confined to their declared field; the observed output incorporates bytes outside the 10-byte ValStr member. No mission invariant ids were supplied for this hypothesis.
