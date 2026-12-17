def gen():
    NOP = 0x00000013
    AUIPC, LUI, ADDI, LW, SW, CSR = 0x17, 0x37, 0x13, 0x03, 0x23, 0x73
    def U(imm20, rd, op): return ((imm20 & 0xFFFFF) << 12) | (rd << 7) | op
    def I(imm, rs1, f3, rd, op): return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op
    def S(imm, rs2, rs1, f3, op): return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | ((imm & 0x1F) << 7) | op
    p = Program()
    p.word(U(0, 28, AUIPC))            # 0  x28 = base
    p.word(U(0, 6, AUIPC))             # 1  x6
    p.word(I(0x100, 6, 0, 6, ADDI))    # 2  x6 = base+4+0x100
    p.word(U(0x12345, 7, LUI))         # 3
    p.word(I(0x678, 7, 0, 7, ADDI))    # 4  x7 = 0x12345678
    p.word(S(0, 7, 6, 2, SW))          # 5  mem[x6] = 0x12345678
    p.word(I(0xAA, 0, 0, 5, ADDI))     # 6  x5 = 0xAA
    p.word(I(8, 0, 0, 2, ADDI))        # 7  x2 = 8
    p.word(I(0x744, 2, 2, 0, CSR))     # 8  csrs mnstatus, x2 (NMIE=1)
    p.word(U(2, 1, LUI))               # 9
    p.word(I(-0x800, 1, 0, 1, ADDI))   # 10 x1 = 0x1800 (MPP=M)
    p.word(I(0x300, 1, 1, 0, CSR))     # 11 csrw mstatus, x1
    auipc_idx = len(p.words)
    p.word(U(0, 1, AUIPC))             # 12
    patch_idx = len(p.words)
    p.word(NOP)                        # 13 patched
    p.word(I(0x305, 1, 1, 0, CSR))     # 14 csrw mtvec, x1
    p.word(I(0x341, 1, 1, 0, CSR))     # 15 csrw mepc, x1
    p.word(NOP)                        # 16
    p.word(NOP)                        # 17
    if len(p.words) % 2: p.word(NOP)
    p.word(0x0080006F)                 # 18 jal x0, +8  -> target word
    p.word(NOP)                        # 19 skipped
    pair_idx = len(p.words)            # 20 even -> 8-byte aligned word
    p.word(I(0, 6, 2, 5, LW))          # lw x5, 0(x6)  ALIGNED (control)
    p.word(0x30200073)                 # mret (lane 1)
    p.word(NOP)
    handler_idx = len(p.words)
    p.word(I(0x342, 0, 2, 10, CSR))    # csrr x10, mcause
    p.word(I(0x341, 0, 2, 12, CSR))    # csrr x12, mepc
    p.word(I(0x343, 0, 2, 13, CSR))    # csrr x13, mtval
    p.word(I(0x300, 0, 2, 14, CSR))    # csrr x14, mstatus
    p.word(I(0, 5, 0, 15, ADDI))       # x15 = x5
    p.word(0x0000006F)                 # j .
    p.words[patch_idx] = I(4*(handler_idx - auipc_idx), 1, 0, 1, ADDI)
    return p.build()
