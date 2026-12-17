def slli(rd, rs1, sh):
    return (sh << 20) | (rs1 << 15) | (1 << 12) | (rd << 7) | 0x13

def make(lpe, dh, ds):
    p = Program()
    idx = {}
    hi = (dh + 0x800) >> 12
    lo = dh - (hi << 12)
    idx['h'] = len(p.words)
    p.auipc(5, hi & 0xFFFFF)
    p.addi(5, 5, lo)
    p.csrw('mtvec', 5)
    p.li(6, 0)
    p.csrw('mseccfg', 6)
    p.li64(6, 0xFFFFFFFFFFFFFFFF)
    p.csrw('pmpaddr0', 6)
    p.li(6, 0x1F)
    p.csrw('pmpcfg0', 6)
    p.li(6, 4 if lpe else 0)
    p.csrw('menvcfg', 6)
    p.li(6, 8)
    p.csrs(0x744, 6)
    p.li(6, 0)
    p.csrw('mscratch', 6)
    hi2 = (ds + 0x800) >> 12
    lo2 = ds - (hi2 << 12)
    idx['s'] = len(p.words)
    p.auipc(6, hi2 & 0xFFFFF)
    p.addi(6, 6, lo2)
    p.csrw('mepc', 6)
    p.li(7, 0x1800)
    p.csrc('mstatus', 7)
    p.li(7, 0x0800)
    p.csrs('mstatus', 7)
    p.mret()
    idx['smode'] = len(p.words)
    p.li64(6, 0x90000000)
    p.jr(6)
    idx['handler'] = len(p.words)
    p.li(7, 1)
    p.word(slli(7, 7, 42))
    p.csrc('mstatus', 7)
    p.li(8, 0x1111)
    p.csrw('mscratch', 8)
    p.csrr(10, 'mscratch')
    p.csrr(11, 'mcause')
    p.li64(7, 0x20000)
    p.sd(7, 8, 0)
    p.csrr(13, 'mcause')
    p.spin()
    return p, idx

def build(lpe):
    p0, i0 = make(lpe, 0, 0)
    dh = (i0['handler'] - i0['h']) * 4
    ds = (i0['smode'] - i0['s']) * 4
    p, i1 = make(lpe, dh, ds)
    if len(p.words) != len(p0.words) or i1 != i0:
        raise ValueError('layout mismatch')
    return p.build()

def gen():
    return build(0)
