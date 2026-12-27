/* Packed pictures (packpic.py has the format). Included by player_art.c when a hack is built with CMA_PACKED; dst is VRAM, so
 * only whole words are written. */

/* walking frames: a bit per tile, then the tiles that are not empty */
#define PACK_CODE_WORDS 320
static void PackTiles(u32 *dst, const u32 *src, u32 size)
{
    u32 n = size / 32, t, m = 0;
    const u32 *mask = src;
    src += (n + 31) / 32;
    for (t = 0; t < n; t++, dst += 8, m >>= 1) {
        if (!(t & 31))
            m = *mask++;
        if (m & 1) {
            dst[0] = src[0]; dst[1] = src[1]; dst[2] = src[2]; dst[3] = src[3];
            dst[4] = src[4]; dst[5] = src[5]; dst[6] = src[6]; dst[7] = src[7];
            src += 8;
        } else {
            dst[0] = 0; dst[1] = 0; dst[2] = 0; dst[3] = 0;
            dst[4] = 0; dst[5] = 0; dst[6] = 0; dst[7] = 0;
        }
    }
}

/* a colour that is not the left neighbour's: number k >= 1 of the list */
static inline __attribute__((always_inline)) u32 PackColour(u32 k, u32 L, u32 A, u32 AR, u32 AL, const u8 *order)
{
    u32 seen = 1 << L, i, q;
    if (A != L) {
        if (!--k)
            return A;
        seen |= 1 << A;
    }
    if (!(seen >> AR & 1)) {
        if (!--k)
            return AR;
        seen |= 1 << AR;
    }
    if (!(seen >> AL & 1)) {
        if (!--k)
            return AL;
        seen |= 1 << AL;
    }
    for (i = 0; i < 16; i++) {
        q = order[i];
        if (!(seen >> q & 1) && !--k)
            return q;
    }
    return 0;
}

/* a 64x64 battle picture; tab: the 20 tables. ROM is slow to run from (more than two screen frames for one picture), so this one
 * is ARM code that runs from a copy on the stack, in the fast RAM (PackDraw). It must not call anything. */
#ifdef __arm__
#define PACK_RAM __attribute__((target("arm"), noinline, noclone, aligned(4), section(".text.pack")))
#else
#define PACK_RAM
#endif
#define PACK_NEXT(e)                                                    \
    do {                                                                \
        u32 n_ = (e) >> 4 & 15;                                         \
        st = (e) >> 8;                                                  \
        if (n_) {                                                       \
            st += acc & ((1 << n_) - 1);                                \
            acc >>= n_;                                                 \
            left -= n_;                                                 \
            if (left <= 16) {                                           \
                acc |= (u32) *p++ << left;                              \
                left += 16;                                             \
            }                                                           \
        }                                                               \
    } while (0)
PACK_RAM void PackContext(u32 *dst, const u32 *src, const u16 *tab)
{
    u8 colours[16];
    const u8 *order = colours;
    u32 up[9], y, t, i, same = 0xFF;            /* up: the row above; same: a bit per tile, "that was a copy too" */
    const u16 *p = (const u16 *) (src + 4);
    u32 acc = p[0] | (u32) p[1] << 16, st = acc & 255, m = 0, e;
    s32 left = 24;
    p += 2;
    acc >>= 8;
    for (i = 0; i < 9; i++)
        up[i] = 0;
    for (i = 0; i < 16; i++)
        colours[i] = src[2 + (i >> 3)] >> (i & 7) * 4 & 15;
    for (y = 0; y < 64; y++) {
        u32 L = 0, AL = 0;
        u32 *out = dst + (y >> 3) * 64 + (y & 7);
        if (!(y & 7))
            m = src[y >> 5] >> (y & 24);
        for (t = 0; t < 8; t++, out += 8) {
            u32 above = up[t], w = above;
            if (m >> t & 1) {
                u32 c = (16 << 8) + st + ((same >> t & 1) << 8);
                if (above == L * 0x11111111)
                    c += 2 << 8;
                e = tab[c];
                PACK_NEXT(e);
                if (!(e & 15)) {
                    u32 A = above & 15;
                    above = above >> 4 | up[t + 1] << 28;       /* from here on: what is above right */
                    same &= ~(1 << t);
#ifdef __arm__              /* the same loop by hand, a third faster */
                    w = 1u << 31;
                    asm volatile (
                        "1:  and   r0, %[ab], #15\n"
                        "    mov   r1, %[st]\n"
                        "    cmp   %[L], %[A]\n"
                        "    addeq r1, r1, #0x100\n"
                        "    cmp   %[A], %[AL]\n"
                        "    addeq r1, r1, #0x200\n"
                        "    cmp   %[A], r0\n"
                        "    addeq r1, r1, #0x400\n"
                        "    cmp   %[L], %[AL]\n"
                        "    addeq r1, r1, #0x800\n"
                        "    mov   r1, r1, lsl #1\n"
                        "    ldrh  r1, [%[tab], r1]\n"
                        "    ands  r2, r1, #0xF0\n"
                        "    mov   %[st], r1, lsr #8\n"
                        "    beq   2f\n"
                        "    mov   r2, r2, lsr #4\n"
                        "    mvn   r3, #0\n"
                        "    bic   r3, %[acc], r3, lsl r2\n"
                        "    add   %[st], %[st], r3\n"
                        "    mov   %[acc], %[acc], lsr r2\n"
                        "    sub   %[left], %[left], r2\n"
                        "    cmp   %[left], #16\n"
                        "    ldrleh r3, [%[p]], #2\n"
                        "    orrle %[acc], %[acc], r3, lsl %[left]\n"
                        "    addle %[left], %[left], #16\n"
                        "2:  ands  r1, r1, #15\n"
                        "    bne   4f\n"
                        "3:  mov   %[AL], %[A]\n"
                        "    mov   %[A], r0\n"
                        "    tst   %[w], #8\n"
                        "    mov   %[w], %[w], lsr #4\n"
                        "    orr   %[w], %[w], %[L], lsl #28\n"
                        "    mov   %[ab], %[ab], lsr #4\n"
                        "    beq   1b\n"
                        "    b     9f\n"
                        "4:  mov   r3, #1\n"
                        "    mov   r2, r3, lsl %[L]\n"
                        "    cmp   %[A], %[L]\n"
                        "    beq   5f\n"
                        "    subs  r1, r1, #1\n"
                        "    moveq %[L], %[A]\n"
                        "    beq   3b\n"
                        "    orr   r2, r2, r3, lsl %[A]\n"
                        "5:  tst   r2, r3, lsl r0\n"
                        "    bne   6f\n"
                        "    subs  r1, r1, #1\n"
                        "    moveq %[L], r0\n"
                        "    beq   3b\n"
                        "    orr   r2, r2, r3, lsl r0\n"
                        "6:  tst   r2, r3, lsl %[AL]\n"
                        "    bne   7f\n"
                        "    subs  r1, r1, #1\n"
                        "    moveq %[L], %[AL]\n"
                        "    beq   3b\n"
                        "    orr   r2, r2, r3, lsl %[AL]\n"
                        "7:  ldr   %[L], %[order]\n"
                        "8:  ldrb  r3, [%[L]], #1\n"
                        "    mov   r3, r2, lsr r3\n"
                        "    tst   r3, #1\n"
                        "    bne   8b\n"
                        "    subs  r1, r1, #1\n"
                        "    bne   8b\n"
                        "    ldrb  %[L], [%[L], #-1]\n"
                        "    b     3b\n"
                        "9:\n"
                        : [ab] "+r" (above), [A] "+r" (A), [AL] "+r" (AL), [L] "+r" (L), [w] "+r" (w), [st] "+r" (st), [acc] "+r" (acc), [left] "+r" (left), [p] "+r" (p)
                        : [tab] "r" (tab), [order] "m" (order) : "r0", "r1", "r2", "r3", "cc", "memory");
#else
                    for (w = 1u << 31;; above >>= 4) {          /* that bit leaves with the eighth pixel */
                        u32 AR = above & 15, last = w & 8;
                        c = st;
                        if (L == A) c += 1 << 8;
                        if (A == AL) c += 2 << 8;
                        if (A == AR) c += 4 << 8;
                        if (L == AL) c += 8 << 8;
                        e = tab[c];
                        PACK_NEXT(e);
                        if (e & 15)
                            L = PackColour(e & 15, L, A, AR, AL, order);
                        AL = A;
                        A = AR;
                        w = w >> 4 | L << 28;
                        if (last)
                            break;
                    }
#endif
                    up[t] = w;
                    *out = w;
                    continue;
                }
            } else
                w = 0;
            same |= 1 << t;
            L = w >> 28;
            AL = above >> 28;
            up[t] = w;
            *out = w;
        }
    }
}
#ifdef __arm__
PACK_RAM void PackEnd(void) {}
#endif

/* tag: 0xCB000000 | second kind << 23 | (address - 0x08000000) / 4 */
static void PackDraw(u32 tag, void *dst, u32 size, const u16 *tab)
{
    const u32 *src = (const u32 *) (0x08000000 + (tag & 0x7FFFFF) * 4);
    if (tag & 0x800000)
    {
        if (*src == (2048 << 8 | 0x10)) {       /* LZ77: the pictures the other way is too slow for */
#ifdef __arm__
            register u32 r0 asm("r0") = (u32) src, r1 asm("r1") = (u32) dst;
            asm volatile ("swi 0x12" : "+r" (r0), "+r" (r1) : : "r2", "r3", "cc", "memory");
#endif
            return;
        }
#ifdef __arm__
        u32 code[PACK_CODE_WORDS], i, n = ((u32) PackEnd - (u32) PackContext) / 4;
        const u32 *from = (const u32 *) PackContext;
        for (i = 0; i < n; i++)
            code[i] = from[i];
        ((void (*)(u32 *, const u32 *, const u16 *)) code)(dst, src, tab);
#else
        PackContext(dst, src, tab);
#endif
    }
    else
        PackTiles(dst, src, size);
}
