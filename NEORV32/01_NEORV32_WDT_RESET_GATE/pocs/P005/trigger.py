def gen():
    p = Program()
    p.label('start')
    p.li(5, 0xfffb0000)        # x5 = WDT CTLR base
    p.lw(6, 5, 0)              # x6 = WDT_CTRL
    p.word(0x00C37413)         # andi x8, x6, 12   (RCAUSE bits 3:2)
    p.li(9, 12)
    p.beq(8, 9, 'done')        # already had WDT-access reset -> finish
    p.li(7, 2)                 # V=2: LOCK=1, EN=0  (vulnerable state)
    p.sw(5, 7, 0)              # write WDT_CTRL
    p.sw(5, 0, 0)              # illegal write to locked WDT_CTRL
    p.lw(6, 5, 0)              # CTRL readback (reached only if no reset)
    p.li(8, 0)                 # RCAUSE observed = 0b00
    p.j('fin')
    p.label('done')
    p.lw(6, 5, 0)              # CTRL after reset
    p.li(8, 12)                # RCAUSE observed = 0b11
    p.label('fin')
    p.add(10, 8, 0)            # a0 = observed RCAUSE
    p.add(11, 6, 0)            # a1 = WDT_CTRL readback
    p.spin()
    return p.build()
