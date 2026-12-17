def gen():
    p = Program()
    # x5 = 0xfffb0000 (WDT CTRL), x9 = 0xfffb0004 (WDT RESET)
    p.emit(0xfffb02b7, 0x00028293, 0x00428493)
    p.emit(0x0002a503)          # lw x10, 0(x5)   CTRL readback (rcause field)
    p.bne(10, 0, 'done')        # after a WDT reset rcause=0b11 -> CTRL=0xC
    p.emit(0x00b00693)          # addi x13, x0, 0x0b   marker: first boot
    p.emit(0x00200313)          # addi x6, x0, 2  TRIGGER: LOCK=1, EN=0
    p.emit(0x0062a023)          # sw x6, 0(x5)    CTRL = 0x00000002
    p.emit(0x0002a583)          # lw x11, 0(x5)   readback #1
    p.emit(0x00100313)          # addi x6, x0, 1
    p.emit(0x0062a023)          # sw x6, 0(x5)    ILLEGAL write to locked CTRL
    p.emit(0x0002a603)          # lw x12, 0(x5)   readback #2
    p.emit(0x0004a023)          # sw x0, 0(x9)    bad password to RESET
    p.emit(0x0002a703)          # lw x14, 0(x5)   readback #3
    p.j('done')
    p.label('done')
    p.spin()
    return p.build()
