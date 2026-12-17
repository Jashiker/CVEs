def gen():
    p = Program()
    # TRIGGER: enter LOCK=1,EN=0 (CTRL=0x00123402) then illegal locked CTRL write + wrong password
    p.word(0xfffb02b7)  # 0x00 lui x5,0xfffb0
    p.word(0x0002a403)  # 0x04 lw x8,0(x5)    read CTRL (RCAUSE)
    p.word(0x00245413)  # 0x08 srli x8,x8,2
    p.word(0x00347713)  # 0x0c andi x14,x8,3  x14=RCAUSE
    p.word(0x02041063)  # 0x10 bne x14,x0,+32 -> 0x30 (reset observed)
    p.word(0x00123337)  # 0x14 lui x6,0x00123
    p.word(0x40230313)  # 0x18 addi x6,x6,0x402 -> timeout=0x1234, EN=0, LOCK=1
    p.word(0x0062a023)  # 0x1c sw x6,0(x5)    lock disabled WDT
    p.word(0x0062a023)  # 0x20 sw x6,0(x5)    illegal write to locked CTRL
    p.word(0x0002a223)  # 0x24 sw x0,4(x5)    wrong password to RESET
    p.word(0x12300493)  # 0x28 addi x9,x0,0x123 (BUG: no reset)
    p.word(0x0000006f)  # 0x2c j .
    p.word(0x45600493)  # 0x30 addi x9,x0,0x456 (reset observed)
    p.word(0x0000006f)  # 0x34 j .
    return p.build()
