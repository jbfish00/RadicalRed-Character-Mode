/* Character Mode: the chosen character on every screen that shows the player (all GBA hacks share this file).
 *
 * Overworld poses (bike, surf, fishing, field move, ..) are put together when the engine copies the frame to VRAM: a
 * body layer shared by everybody (16 clothing roles) in the character's colours + the character's own head, 1.7 KB per
 * character. The engine only sees ordinary image tables whose `data` is a tag 0xCAkkffff instead of a pointer:
 *   kind 0  pose ffff of the family's list         kind 1  battle back pose ffff
 *   kind 2  frame ffff of the character's own walking sheet
 * tools/player_art/player_art.py lays the data out, compiles this file and installs the hooks. */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16; typedef unsigned int u32; typedef int s32;

#define REC_ROLES   1536        /* 16 bytes per family: clothing role -> palette index */
#define REC_META    1568        /* per direction: s8 top row, s8 right edge, 2 unused; then u8 chin row, u8 own pictures per family (0 = none, n = the n-th hero of the family's list), 1 unused; then 3 x 8 rows to drop */
#define REC_PAL     1608        /* the walking palette */
#define REC_ICON    1640        /* 16x16 head for the town map */
#define REC_ITEM    1768        /* 16 bytes per family: like REC_ROLES, for the thing held in front of the face */
#define REC_SHIFT   1800        /* 16 bytes per family: s8 per front layer, how far that thing moves to the right */
#define REC_SIZE    1832

struct Frame { s8 dx; s8 chin; u8 dir; u8 front; };

/* eight pixels of a 32-pixel row, from pixel p on (p may lie outside) */
static inline u32 Eight(const u32 *h, s32 p)
{
    s32 q = p >> 3, r = (p & 7) * 4;
    u32 w = 0;
    if (q >= 0 && q < 4)
        w = h[q] >> r;
    if (r && q + 1 >= 0 && q + 1 < 4)
        w |= h[q + 1] << (32 - r);
    return w;
}

/* 15 in every pixel that is not empty */
static inline u32 Solid(u32 w)
{
    w |= w >> 1;
    return ((w | w >> 2) & 0x11111111) * 15;
}

static inline u32 Paint(u32 b, const u8 *roles)
{
    u32 w = 0, i;
    for (i = 0; b; i += 4, b >>= 4)
        if (b & 15)
            w |= (u32) roles[b & 15] << i;
    return w;
}

/* One 32x32 frame. rec: character, fam: poses_<fam>.bin (family famno), frames: how many frames it has. dst: 16 tiles. */
void CMA_Pose(u32 *dst, const u8 *rec, const u8 *fam, u32 frames, u32 famno, u32 k)
{
    const struct Frame *f = (const struct Frame *) fam + k;
    const u32 *body = (const u32 *) (fam + frames * 4) + k * 128;
    const u32 *front = f->front ? (const u32 *) (fam + frames * 4) + (frames + f->front - 1) * 128 : 0;
    const u32 *head = (const u32 *) rec + f->dir * 128;
    const s8 *meta = (const s8 *) rec + REC_META + f->dir * 4;
    const u8 *drop = rec + REC_META + 16 + f->dir * 8;
    s32 oy = f->chin - ((const u8 *) rec)[REC_META + 12];
    const u8 *roles = rec + REC_ROLES + famno * 16, *item = rec + REC_ITEM + famno * 16;
    s32 over = meta[1] + f->dx - 31, dx, fx, n, y, x, i;
    u8 row[33];

    if (over < 0) over = 0;
    if (over > 6) over = 6;
    dx = f->dx - over;                          /* the head's own shift */
    fx = front ? over - ((const s8 *) rec)[REC_SHIFT + famno * 16 + f->front - 1] : 0;
    for (i = 0; i < 32; i++)
        row[i] = i + 1;                         /* 0 = nothing there */
    n = -(meta[0] + oy);
    for (; n > 0 && n <= 8; n--) {              /* a tall hat leaves the picture: give up the row that is missed least */
        for (i = *drop++; i > 0; i--)
            row[i] = row[i - 1];
        row[0] = 0;
    }
    for (y = 0; y < 32; y++) {
        s32 s = y - oy;
        const u32 *h = 0;
        if (s >= 0 && s < 32 && row[s])
            h = head + (row[s] - 1) * 4;
        for (x = 0; x < 4; x++) {
            u32 fr = front ? Eight(front + y * 4, x * 8 + fx) : 0;
            u32 m = Solid(fr), hw = h ? Eight(h, x * 8 - dx) & ~m : 0;
            u32 w = Paint(fr, item);
            m |= Solid(hw);
            w |= Paint(Eight(body + y * 4, x * 8 + over) & ~m, roles);
            dst[((y >> 3) * 4 + x) * 8 + (y & 7)] = w | hw;
        }
    }
}

/* the repaired pixels of a frame (holes beside a small head, a rod that would float): x | y << 5 | colour << 10 */
void CMA_Fix(u32 *dst, const u16 *fix, u32 recs, u32 frames, u32 rec, u32 k)
{
    const u16 *t = fix + rec * frames + k, *e = fix + recs * frames + 1;
    const u16 *p = e + t[0], *end = e + t[1];
    for (; p < end; p++) {
        u32 v = *p, x = v & 31, y = v >> 5 & 31, s = (x & 7) * 4;
        u32 *w = dst + ((y >> 3) * 4 + (x >> 3)) * 8 + (y & 7);
        *w = (*w & ~(15u << s)) | (v >> 10) << s;
    }
}

/* One 64x64 battle frame: 64 bits "tile is not empty", then those tiles; or LZ77 data (first byte 0x10, second word's
 * tiles never start that way because the list is preceded by a zero word). */
void CMA_Tiles(u32 *dst, const u32 *src)
{
    u32 t, i, m = 0;
    const u32 *mask = src;
    src += 2;
    for (t = 0; t < 64; t++, dst += 8, m >>= 1) {
        if (!(t & 31))
            m = *mask++;
        if (m & 1) {
            for (i = 0; i < 8; i++)
                dst[i] = *src++;
        } else {
            for (i = 0; i < 8; i++)
                dst[i] = 0;
        }
    }
}

#ifndef HOST
#include "player_art_defs.h"

#define FlagGet     ((u8 (*)(u16)) (CMA_FLAGGET | 1))
#define VarGet      ((u16 (*)(u16)) (CMA_VARGET | 1))
#define CpuSet      ((void (*)(const void *, void *, u32)) (CMA_CPUSET | 1))
#define LZ77Vram    ((void (*)(const void *, void *)) (CMA_LZVRAM | 1))
#define LZ77Wram    ((void (*)(const void *, void *)) (CMA_LZWRAM | 1))

struct Info { u8 b[36]; };
struct Img { u32 data; u16 size; u16 pad; };
struct Sheet { const void *data; u16 size, tag; };
struct Pal { const void *data; u16 tag; };

/* chosen character (0-based) or -1 */
static s32 Chosen(void)
{
    u32 c;
    if (!FlagGet(CMA_FLAG))
        return -1;
    c = VarGet(CMA_VAR);
    return c >= 1 && c <= CMA_CHARS ? (s32) c - 1 : -1;
}

/* the character's record number, or -1 when there is no walking sheet */
static s32 Record(void)
{
    s32 c = Chosen();
    return c < 0 ? -1 : (s32) ((const u8 *) CMA_RECNO)[c] - 1;
}

/* ---------------------------------------------------------------- overworld */
#ifdef CMA_INFO_OLD
const void *CMA_GetObjectEventGraphicsInfo(CMA_GFXID_T id)
{
    const u8 *p = (const u8 *) CMA_IDS;             /* graphics id (u16), state (u16) .. 0xFFFF */
    CMA_GFXID_T want = id;
    for (; p[0] != 0xFF || p[1] != 0xFF; p += 4)
        if (*(const u16 *) p == want) {
            s32 r = Record();
            if (r >= 0)
                return (const struct Info *) CMA_INFOS + r * CMA_STATES + *(const u16 *) (p + 2);
            break;
        }
    return ((const void *(*)(CMA_GFXID_T)) (CMA_INFO_OLD | 1))(id);
}
#endif

static void Draw(u32 tag, void *dst)
{
    u32 k = tag & 0xFFFF, kind = tag >> 16 & 0xFF;
    s32 c;

    if (kind == 1) {
        c = Chosen();
        if (c >= 0) {
            const u32 *p = ((const u32 *const *) CMA_BACKS)[c * 5 + k];
            if (*(const u8 *) p == 0x10 && p[0] >> 8 == 2048)
                LZ77Vram(p, dst);
            else
                CMA_Tiles(dst, p);
        }
        return;
    }
    c = Record();
    if (c < 0)
        return;
    if (kind == 2) {
        const struct Img *im = *(const struct Img *const *) (((const u32 *const *) CMA_WALK)[c] + 7) + k;
        CpuSet((const void *) im->data, dst, im->size / 4 | 0x4000000);
        return;
    }
    {
        const u8 *rec = (const u8 *) CMA_RECS + c * REC_SIZE;
        u32 own = rec[REC_META + 13 + CMA_FAMNO];
        if (own) {                                  /* a hero these poses were drawn for keeps the original pictures */
            CpuSet((const u8 *) CMA_FAM + CMA_FAM_OWN + ((own - 1) * CMA_FRAMES + k) * 512, dst, 128 | 0x4000000);
            return;
        }
        CMA_Pose(dst, rec, (const u8 *) CMA_FAM, CMA_FRAMES, CMA_FAMNO, k);
        CMA_Fix(dst, (const u16 *) CMA_FIX, CMA_RECCOUNT, CMA_FRAMES, c, k);
    }
}

struct Req { u32 src; u8 *dst; u16 size, pad; };
void CMA_ProcessSpriteCopyRequests(void)
{
    volatile u8 *go = (volatile u8 *) CMA_REQ_GO, *count = (volatile u8 *) CMA_REQ_COUNT;
    if (*go) {
        struct Req *r = (struct Req *) CMA_REQS;
        for (; *count > 0; (*count)--, r++) {
            if (r->src >> 24 == 0xCA)
                Draw(r->src, r->dst);
            else
                CpuSet((const void *) r->src, r->dst, r->size / 2);
        }
        *go = 0;
    }
}

/* ---------------------------------------------------------------- battle back sprite */
#ifdef CMA_BACK_OLD
#define gBattleTypeFlags (*(volatile u32 *) CMA_BATTLETYPE)
#define InBattle()  (*(volatile u8 *) (CMA_GMAIN + 0x439) & 2)
#define Gender()    ((*(const u8 *const *) CMA_SB2)[8])
struct Template { u16 tileTag, paletteTag; const void *oam, *anims, *images, *affine, *cb; };

static s32 InBattleChar(void)
{
    return gBattleTypeFlags & CMA_LINKBATTLE ? -1 : Chosen();
}

void CMA_SetTrainerBack(u16 id, u8 pos)
{
    ((void (*)(u16, u8)) (CMA_BACK_OLD | 1))(id, pos);
    if (!(pos & 1) && id == Gender() && InBattleChar() >= 0) {
        struct Template *t = (struct Template *) CMA_TEMPLATE;
        t->images = (const void *) CMA_BACKIMGS;
        t->anims = (const void *) CMA_BACKANIMS;
    }
}
#endif

/* ---------------------------------------------------------------- palettes and front pictures
 * The hero's own picture and colours are asked for by address: outside battle that is the trainer card, the Hall of
 * Fame .., inside battle the back sprite's colours. */
#ifdef CMA_LCP_OLD
void CMA_LoadCompressedPalette(const u32 *src, u16 offset, u16 size)
{
    s32 c;
    if (InBattle()) {
        if (src == ((const u32 *const *) CMA_BACKPALS_OLD)[Gender() * 2] && (c = InBattleChar()) >= 0)
            src = (const u32 *) (CMA_BACKPALS + c * 40);
    }
#ifdef CMA_FRONTS
    else if ((src == *(const u32 *const *) CMA_FRONTPAL_M || src == *(const u32 *const *) CMA_FRONTPAL_F)
             && !*(volatile u8 *) CMA_LINKED && (c = Chosen()) >= 0 && ((const u32 *const *) CMA_FRONTS)[c * 2 + 1])
        src = ((const u32 *const *) CMA_FRONTS)[c * 2 + 1];
#endif
    ((void (*)(const u32 *, u16, u16)) (CMA_LCP_OLD | 1))(src, offset, size);
}
#endif

#ifdef CMA_DPT_OLD
u32 CMA_DecompressPicFromTable(const struct Sheet *src, void *buffer, s32 species)
{
    s32 c;
    if (!InBattle() && (src->data == ((const struct Sheet *) CMA_FRONTPIC_M)->data || src->data == ((const struct Sheet *) CMA_FRONTPIC_F)->data)
        && !*(volatile u8 *) CMA_LINKED && (c = Chosen()) >= 0 && ((const u32 *const *) CMA_FRONTS)[c * 2]) {
        LZ77Wram(((const u32 *const *) CMA_FRONTS)[c * 2], buffer);
        return 0;
    }
    return ((u32 (*)(const struct Sheet *, void *, s32)) (CMA_DPT_OLD | 1))(src, buffer, species);
}
#endif

/* ---------------------------------------------------------------- where the picture stands on the trainer card
 * The card's frame is 72 pixels wide and the heroes' pictures start at 13: a wide picture (Iris, Leon ..) lost its last
 * columns. Characters start at 8. `one` = the front/back argument, always 1 here (its register carries the jump). */
#ifdef CMA_CARDPIC
u16 CMA_CardPic(u32 id, u32 one, u32 x, u32 y, u32 pal, u32 window)
{
    if (!*(volatile u8 *) CMA_LINKED && Chosen() >= 0)
        x = 8;
    return ((u16 (*)(u32, u32, u32, u32, u32, u32)) (CMA_CARDPIC | 1))(id, 1, x, y, pal, window);
}
#endif

/* ---------------------------------------------------------------- the head on the town map */
#ifdef CMA_ICONS
#ifdef CMA_ICON_LZ
void CMA_IconGfxLZ(const void *src, void *dst)
{
    s32 r = Record();
    if (r >= 0)
        CpuSet((const u8 *) CMA_RECS + r * REC_SIZE + REC_ICON, dst, 32 | 0x4000000);
    else
        LZ77Wram(src, dst);
}
#endif

#ifdef CMA_LSS
u16 CMA_IconSheet(struct Sheet *s)
{
    s32 r = Record();
    if (r >= 0)
        s->data = (const u8 *) CMA_RECS + r * REC_SIZE + REC_ICON;
    return ((u16 (*)(const struct Sheet *)) (CMA_LSS | 1))(s);
}
#endif

u8 CMA_IconPal(struct Pal *p)
{
    s32 r = Record();
    if (r >= 0)
        p->data = (const u8 *) CMA_RECS + r * REC_SIZE + REC_PAL;
    return ((u8 (*)(const struct Pal *)) (CMA_LSP | 1))(p);
}
#endif

/* ---------------------------------------------------------------- the picture that slides in before an Elite Four battle
 * CreateTrainerSprite's two loads: the hero's picture is asked for by table entry. */
#ifdef CMA_MUGPAL
static s32 HeroFront(const void *data)
{
    if (data != ((const struct Sheet *) CMA_FRONTPIC_M)->data && data != ((const struct Sheet *) CMA_FRONTPIC_F)->data
        && data != *(const void *const *) CMA_FRONTPAL_M && data != *(const void *const *) CMA_FRONTPAL_F)
        return -1;
    return *(volatile u8 *) CMA_LINKED ? -1 : Chosen();
}

void CMA_MugPal(const struct Pal *p, void *buffer)
{
    struct Pal q = *p;
    s32 c = HeroFront(p->data);
    if (c >= 0 && ((const u32 *const *) CMA_FRONTS)[c * 2 + 1])
        q.data = ((const u32 *const *) CMA_FRONTS)[c * 2 + 1];
    ((void (*)(const struct Pal *, void *)) (CMA_MUGPAL | 1))(&q, buffer);
}

void CMA_MugGfx(const struct Sheet *p, void *buffer)
{
    struct Sheet q = *p;
    s32 c = HeroFront(p->data);
    if (c >= 0 && ((const u32 *const *) CMA_FRONTS)[c * 2])
        q.data = ((const u32 *const *) CMA_FRONTS)[c * 2];
    ((void (*)(const struct Sheet *, void *)) (CMA_MUGGFX | 1))(&q, buffer);
}
#endif
#endif
