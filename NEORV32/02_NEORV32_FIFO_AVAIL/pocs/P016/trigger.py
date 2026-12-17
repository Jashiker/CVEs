def gen():
    p = Program()
    p.li(1, 0xFFFA0000)
    p.li(2, 3)
    p.sw(1, 2, 0)          # TRNG enable + FIFO clear
    p.li(5, 40)
    p.label('dly')
    p.addi(5, 5, -1)
    p.bnez(5, 'dly')
    p.nop(); p.nop(); p.nop(); p.nop(); p.nop()
    p.lw(10, 1, 4)         # DATA read #1 (response lands in avail/empty mismatch cycle)
    p.lw(11, 1, 4)
    p.lw(12, 1, 4)
    p.lw(13, 1, 4)
    p.lw(14, 1, 4)
    p.lw(15, 1, 0)         # CTRL
    p.li(6, 45)
    p.label('dly2')
    p.addi(6, 6, -1)
    p.bnez(6, 'dly2')
    p.lw(7, 1, 4)          # DATA after next byte arrival
    p.lw(8, 1, 4)
    p.lw(9, 1, 0)          # CTRL
    p.spin()
    return p.build()
