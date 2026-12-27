/* Character Mode: the chosen character on every screen that shows the player (all GBA hacks share this file).
 *
 * Overworld poses (bike, surf, fishing, field move, ..) are put together when the engine copies the frame to VRAM: a
 * body layer shared by everybody (16 clothing roles) in the character's colours + the character's own head, 1.7 KB per
 * character. The engine only sees ordinary image tables whose `data` is a tag 0xCAkkffff instead of a pointer:
 *   kind 0  pose ffff of the family's list         kind 1  battle back pose ffff
 *   kind 2  frame ffff of the character's own walking sheet
 * tools/player_art/player_art.py lays the data out, compiles this file and installs the hooks. */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16; typedef unsigned int u32; typedef int s32;

#ifndef HOST
#include "player_art_defs.h"
#endif

/* CMA_PACKED: for a ROM without room (packpic.py): the record starts at its colours, the heads follow as boxes; records, repaired
 * pixels and graphics infos are tables of pointers. All other hacks: 3 heads of 512 bytes come first, record by record. */
#ifdef CMA_PACKED
#define REC_HEAD    1536
#define RecAt(r)    (((const u8 *const *) CMA_RECS)[r])
#define InfosOf(r)  (((const struct Info *const *) CMA_INFOS)[r])
#else
#define REC_HEAD    0
#define RecAt(r)    ((const u8 *) CMA_RECS + (r) * REC_SIZE)
#define InfosOf(r)  ((const struct Info *) CMA_INFOS + (r) * CMA_STATES)
#endif
#define REC_ROLES   (1536 - REC_HEAD)        /* 16 bytes per family: clothing role -> palette index */
#define REC_META    (1568 - REC_HEAD)        /* per direction: s8 top row, s8 right edge, 2 unused; then u8 chin row, u8 own pictures per family (0 = none, n = the n-th hero of the family's list), 1 unused; then 3 x 8 rows to drop */
#define REC_PAL     (1608 - REC_HEAD)        /* the walking palette */
#define REC_ICON    (1640 - REC_HEAD)        /* 16x16 head for the town map */
#define REC_ITEM    (1768 - REC_HEAD)        /* 16 bytes per family: like REC_ROLES, for the thing held in front of the face */
#define REC_SHIFT   (1800 - REC_HEAD)        /* 16 bytes per family: s8 per front layer, how far that thing moves to the right */
#define REC_SIZE    1832

struct Frame { s8 dx; s8 chin; u8 dir; u8 front; };

#ifdef CMA_PACKED
#include "packpic.c"
/* a 32x32 picture of which only this part is stored: rows y0.. before y1, words q0.. before q1, from data[at] on */
struct Box { u16 at; u8 y0, y1, q0, q1; };
static inline u32 EightOf(const struct Box *b, const u32 *data, s32 y, s32 p)
{
    s32 q = (p >> 3) - b->q0, r = (p & 7) * 4, n = b->q1 - b->q0;
    u32 w = 0;
    if (y < b->y0 || y >= b->y1 || q < -1 || q >= n)
        return 0;
    data += b->at + (y - b->y0) * n + q;
    if (q >= 0)
        w = data[0] >> r;
    if (r && q + 1 < n)
        w |= data[1] << (32 - r);
    return w;
}
#endif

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
#ifdef CMA_PACKED       /* frames, how many boxes (u32), boxes, data; record: .., 3 boxes, 2 bytes, data */
    const struct Box *box = (const struct Box *) (fam + frames * 4 + 4);
    const u32 *pics = (const u32 *) box + (((const u32 *) box)[-1] * 6 + 3) / 4;
    const struct Box *body = box + k, *front = f->front ? box + frames + f->front - 1 : 0;
    const struct Box *head = (const struct Box *) (rec + REC_SIZE - REC_HEAD) + f->dir;
    const u32 *heads = (const u32 *) (rec + REC_SIZE - REC_HEAD + 20);
#else
    const u32 *body = (const u32 *) (fam + frames * 4) + k * 128;
    const u32 *front = f->front ? (const u32 *) (fam + frames * 4) + (frames + f->front - 1) * 128 : 0;
    const u32 *head = (const u32 *) rec + f->dir * 128;
#endif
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
#ifdef CMA_PACKED
        s32 h = s >= 0 && s < 32 ? row[s] : 0;
        for (x = 0; x < 4; x++) {
            u32 fr = front ? EightOf(front, pics, y, x * 8 + fx) : 0;
            u32 m = Solid(fr), hw = h ? EightOf(head, heads, h - 1, x * 8 - dx) & ~m : 0;
            u32 w = Paint(fr, item);
            m |= Solid(hw);
            w |= Paint(EightOf(body, pics, y, x * 8 + over) & ~m, roles);
            dst[((y >> 3) * 4 + x) * 8 + (y & 7)] = w | hw;
        }
#else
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
#endif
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
#ifdef CMA_ACTIVE       /* ROWE 2: Character Mode's own check; the character's number is a byte of the save block */
    if (!((u8 (*)(void)) (CMA_ACTIVE | 1))())
        return -1;
    c = (*(const u8 *const *) CMA_SB1)[CMA_CHARBYTE];
    return c < CMA_CHARS ? (s32) c : -1;
#elif defined CMA_ACTIVECHAR    /* the source ports: Character Mode's own function, 1.. or 0 */
    c = ((u16 (*)(void)) (CMA_ACTIVECHAR | 1))();
    return c >= 1 && c <= CMA_CHARS ? (s32) c - 1 : -1;
#else
    if (!FlagGet(CMA_FLAG))
        return -1;
    c = VarGet(CMA_VAR);
    return c >= 1 && c <= CMA_CHARS ? (s32) c - 1 : -1;
#endif
}

/* the character's record number, or -1 when there is no walking sheet */
static s32 Record(void)
{
    s32 c = Chosen();
    return c < 0 ? -1 : (s32) ((const u8 *) CMA_RECNO)[c] - 1;
}

/* the picture tables belong to every trainer: the hero's entry is the one of his own sex (in Hoenn the other one is the rival) */
#ifdef CMA_SB2_FIXED        /* Ruby: the save block itself, not a pointer to it */
#define SaveGender()  (((const u8 *) CMA_SB2)[8])
#else
#define SaveGender()  ((*(const u8 *const *) CMA_SB2)[8])
#endif
/* CMA_HEROES (expansion): one or more outfits, a value of the save's "sex" each: {number of the front picture, of the battle
 * back, of the front picture on the trainer card}, looked up in gTrainerSprites (32 bytes each) and gTrainerBacksprites (24 bytes each): picture at 4, colours at 12, their tag at 16 */
#ifdef CMA_HEROES
static const u8 sHeroes[][3] = { CMA_HEROES };
static const u8 *Hero(void)
{
    u32 g = SaveGender();
    return sHeroes[g < sizeof(sHeroes) / 3 ? g : 0];
}
#define FrontOf(id)  ((const u32 *) (CMA_FRONTTAB + (id) * 32))
#define BackOf(id)   ((const u32 *) (CMA_BACKTAB + (id) * 24))
#endif
/* a new game's first scene ("are you a boy or a girl?") shows the two heroes while the old save is still in memory: its functions
 * are the main callback then */
#ifdef CMA_SPEECH_LO
#define NewGame()   (*(const u32 *) (CMA_GMAIN + 4) >= CMA_SPEECH_LO && *(const u32 *) (CMA_GMAIN + 4) < CMA_SPEECH_HI)
#else
#define NewGame()   0
#endif
#ifdef CMA_FRONTS
static s32 HeroFront(const void *data)
{
#ifdef CMA_HEROES
    const u32 *t = FrontOf(Hero()[0]), *card = FrontOf(Hero()[2]);
    if ((u32) data != t[1] && (u32) data != t[3] && (u32) data != card[1] && (u32) data != card[3])
        return -1;
    if (NewGame())
        return -1;
#else
    s32 g = SaveGender() ? 1 : 0;
    if (NewGame())
        return -1;
    if (data != *(const void *const *) (g ? CMA_FRONTPIC_F : CMA_FRONTPIC_M) && data != *(const void *const *) (g ? CMA_FRONTPAL_F : CMA_FRONTPAL_M))
        return -1;
#endif
    return *(volatile u8 *) CMA_LINKED ? -1 : Chosen();
}
#define FRONT(c)     (((const u32 *const *) CMA_FRONTS)[(c) * 2])
#define FRONTPAL(c)  (((const u32 *const *) CMA_FRONTS)[(c) * 2 + 1])
#endif

/* ---------------------------------------------------------------- overworld */
#ifdef CMA_INFO_OLD
const void *CMA_GetObjectEventGraphicsInfo(CMA_GFXID_T id)
{
    const u8 *p = (const u8 *) CMA_IDS;             /* graphics id (u16), state (u16) .. 0xFFFF */
    CMA_GFXID_T want = id;
#ifdef CMA_WALKTABLE        /* CFRU: the walking pictures of the characters are the table with this high byte; the variable
                             * that names one keeps its value when Character Mode is switched off */
    if (id >> 8 == CMA_WALKTABLE && Chosen() < 0)
        id = want = (*(const u8 *const *) CMA_SB2)[8] ? CMA_HERO_F : CMA_HERO_M;
#endif
#ifdef CMA_VSBIKE_VAR       /* CFRU: a costume's picture for the Vs. Seeker on the bike (the engine reads it and drops it) */
    if ((id == 6 || id == 13) && Chosen() >= 0 && VarGet(CMA_VSBIKE_VAR))
        id = want = VarGet(CMA_VSBIKE_VAR);
#endif
    for (; p[0] != 0xFF || p[1] != 0xFF; p += 4)
        if (*(const u16 *) p == want) {
            s32 r = Record();
            if (r >= 0)
                return InfosOf(r) + *(const u16 *) (p + 2);
            break;
        }
    return ((const void *(*)(CMA_GFXID_T)) (CMA_INFO_OLD | 1))(id);
}
#endif

/* Elite Redux (made from source): the compiler has put GetObjectEventGraphicsInfo into its thirty callers. Character Mode already
 * looks at the player's sprite every frame there, before its animation runs, and gives it the walking pictures; it does so for all
 * states now, and the colours are only loaded again when the engine has put the hero's back. */
#ifdef CMA_FIXPLAYER
#define At32(p, o)  (*(u32 *) ((u8 *) (p) + (o)))
static const u8 *HeroLook(u32 id)
{
    const u16 *p = (const u16 *) CMA_IDS;
    s32 r = Record();
    if (r < 0)
        return 0;
    if (id == CMA_WALK_M || id == CMA_WALK_F)
        return ((const u8 *const *) CMA_WALK)[Chosen()];
    for (; p[0] != 0xFFFF; p += 2)
        if (p[0] == id)
            return (const u8 *) (InfosOf(r) + p[1]);
    return 0;
}

void CMA_FixPlayer(const u8 *object, u8 *s)
{
    const u8 *look = HeroLook(*(const u16 *) (object + 4)), *oam;
    const u16 *p, *q;
    u32 slot, i;
    if (!look)
        return;
    if (At32(s, 0x0C) != At32(look, 0x1C)) {
        oam = (const u8 *) At32(look, 0x10);
        s[1] = (s[1] & 0x3F) | (oam[1] & 0xC0);
        s[3] = (s[3] & 0x3F) | (oam[3] & 0xC0);
        At32(s, 0x0C) = At32(look, 0x1C);
        At32(s, 0x18) = At32(look, 0x14);
        s[0x28] = -(*(const s16 *) (look + 8) >> 1);
        s[0x29] = -(*(const s16 *) (look + 10) >> 1);
        /* the engine has already asked for the hero's frame, and asks again only with the next step */
        i = ((const u32 *const *) At32(s, 0x08))[s[0x2A]][s[0x2B]] & 0xFFFF;
        if (i < 0x8000 && *(volatile u8 *) CMA_REQ_COUNT < 64) {
            u32 *to = (u32 *) (CMA_REQS + 12 * (*(volatile u8 *) CMA_REQ_COUNT)++);
            const u32 *im = (const u32 *) At32(look, 0x1C) + 2 * i;
            to[0] = im[0];
            to[1] = 0x06010000 + (*(const u16 *) (s + 4) & 0x3FF) * 32;
            to[2] = im[1];
        }
    }
    slot = look[0x0C] & 15;
    p = (const u16 *) (RecAt(Record()) + REC_PAL);
    q = (const u16 *) CMA_PLTT + 0x100 + slot * 16;
    for (i = 1; i < 16; i++)
        if (p[i] != q[i]) {
            ((void (*)(const void *, u16, u16)) (CMA_LOADPAL | 1))(p, 0x100 + slot * 16, 32);
            ((void (*)(u8)) (CMA_WEATHERPAL | 1))(slot);
            break;
        }
}

/* A person's picture outside the map: the decorating hero; the rival's picture that stands for the hero in the cable car and beside
 * the name on the naming screen (there the character is chosen before the name). */
u8 CMA_Person(u16 id, void *cb, s16 x, s16 y, u8 subpriority)
{
    u32 g = SaveGender() ? 1 : 0, n;
    const u8 *look = 0;
    struct Pal pal;
    struct { u16 tileTag, palTag; u32 oam, anims, images, affine; void *cb; } t;
    if (id == (g ? CMA_RIVAL_WALK_F : CMA_RIVAL_WALK_M) && ((u32) cb == (CMA_CABLECB | 1) || *(const u32 *) (CMA_GMAIN + 4) == (CMA_NAMING | 1)))
        id = g ? CMA_WALK_F : CMA_WALK_M;
    if (!*(volatile u8 *) CMA_LINKED)
        look = HeroLook(id);
    if (!look)
        return ((u8 (*)(u16, void *, s16, s16, u8)) (CMA_PERSON_OLD | 1))(id, cb, x, y, subpriority);
    pal.data = RecAt(Record()) + REC_PAL;
    pal.tag = *(const u16 *) (look + 2);
    ((u8 (*)(const struct Pal *)) (CMA_LSP | 1))(&pal);
    t.tileTag = 0xFFFF;
    t.palTag = pal.tag;
    t.oam = At32(look, 0x10);
    t.anims = At32(look, 0x18);
    t.images = At32(look, 0x1C);
    t.affine = At32(look, 0x20);
    t.cb = cb;
    n = ((u8 (*)(const void *, s16, s16, u8)) (CMA_CREATESPRITE | 1))(&t, x, y, subpriority);
    if (n < 64) {
        u8 *s = (u8 *) CMA_SPRITES + n * 0x44;
        ((void (*)(void *, u32)) (CMA_SUBSPRITES | 1))(s, At32(look, 0x14));
        s[0x42] = (s[0x42] & 0x3F) | 2 << 6;            /* parts of it do not change their priority */
    }
    return n;
}
#endif

/* CFRU asks a variable per state which picture the player has (0 = the hero). It is empty in a save from before the walking
 * pictures and after "default" at a wardrobe: then the chosen character, not the hero. */
#ifdef CMA_CUSTOM_OLD
u16 CMA_CustomGraphicsId(u8 state)
{
#ifdef CMA_WORN_WALK        /* Unbound: a chosen character is that character whatever the wardrobe's variables say, except where the
                             * story shows somebody or something else: nobody, asleep, a submarine (CMA_WORN_KEEP) */
    if (Record() >= 0) {
        static const u16 keep[] = { CMA_WORN_KEEP };
        u32 v, i;
        if (state)
            return 0;                       /* the hero's own numbers: CMA_GetObjectEventGraphicsInfo has his pictures */
        v = VarGet(CMA_WORN_WALK);
        for (i = 0; i < sizeof(keep) / 2; i++)
            if (keep[i] == v)
                return v;
    }
#endif
    u16 id = ((u16 (*)(u8)) (CMA_CUSTOM_OLD | 1))(state);
    s32 c;
    if (!id && state == 0 && (c = Chosen()) >= 0)
        id = ((const u16 *) CMA_WALKIDS)[c];
    return id;
}
#endif

static void Draw(u32 tag, void *dst)
{
    u32 k = tag & 0xFFFF, kind = tag >> 16 & 0xFF;
    s32 c;

    if (kind == 1) {
        c = Chosen();
        if (c >= 0) {
#ifdef CMA_PACKED
            PackDraw(((const u32 *) CMA_BACKS)[c * 5 + k], dst, 2048, (const u16 *) CMA_PACKTAB);
#else
            const u32 *p = ((const u32 *const *) CMA_BACKS)[c * 5 + k];
            if (*(const u8 *) p == 0x10 && p[0] >> 8 == 2048)
                LZ77Vram(p, dst);
            else
                CMA_Tiles(dst, p);
#endif
        }
        return;
    }
    c = Record();
    if (c < 0)
        return;
    if (kind == 2) {
        const struct Img *im = *(const struct Img *const *) (((const u32 *const *) CMA_WALK)[Chosen()] + 7) + k;
#ifdef CMA_PACKED
        if (im->data >> 24 == 0xCB) {
            PackDraw(im->data, dst, im->size, 0);
            return;
        }
#endif
        CpuSet((const void *) im->data, dst, im->size / 4 | 0x4000000);
        return;
    }
    {
        const u8 *rec = RecAt(c);
        u32 own = rec[REC_META + 13 + CMA_FAMNO];
        if (own) {                                  /* a hero these poses were drawn for keeps the original pictures */
#ifdef CMA_PACKED
            PackDraw(((const u32 *) CMA_FAM_OWN)[(own - 1) * CMA_FRAMES + k], dst, 512, 0);
#else
            CpuSet((const u8 *) CMA_FAM + CMA_FAM_OWN + ((own - 1) * CMA_FRAMES + k) * 512, dst, 128 | 0x4000000);
#endif
            return;
        }
        CMA_Pose(dst, rec, (const u8 *) CMA_FAM, CMA_FRAMES, CMA_FAMNO, k);
#ifdef CMA_PACKED       /* a list per character */
        CMA_Fix(dst, ((const u16 *const *) CMA_FIX)[c], 1, CMA_FRAMES, 0, k);
#else
        CMA_Fix(dst, (const u16 *) CMA_FIX, CMA_RECCOUNT, CMA_FRAMES, c, k);
#endif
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
#ifdef CMA_PACKED       /* any picture of the hack */
            else if (r->src >> 24 == 0xCB)
                PackDraw(r->src, r->dst, r->size, (const u16 *) CMA_PACKTAB);
#endif
            else
                CpuSet((const void *) r->src, r->dst, r->size / 2);
        }
        *go = 0;
    }
}

/* ---------------------------------------------------------------- battle back sprite */
#if defined CMA_BACK_OLD || defined CMA_BACKID
#define gBattleTypeFlags (*(volatile u32 *) CMA_BATTLETYPE)
#ifndef CMA_INBATTLE
#define CMA_INBATTLE  (CMA_GMAIN + 0x439)
#endif
#define InBattle()  (*(volatile u8 *) CMA_INBATTLE & 2)
#define Gender()    SaveGender()
struct Template { u16 tileTag, paletteTag; const void *oam, *anims, *images, *affine, *cb; };

static s32 InBattleChar(void)
{
    s32 c = gBattleTypeFlags & CMA_LINKBATTLE ? -1 : Chosen();
#ifdef CMA_BACKS            /* someone who is no longer offered may still be in an old save: no pictures, so the hero's */
    if (c >= 0 && !((const u32 *) CMA_BACKS)[c * 5])
        return -1;
#endif
    return c;
}

#ifdef CMA_HEROES
static u32 HeroBack(void)
{
#ifdef CMA_SAFARIBACK       /* Spirits: the Safari Zone still has the two old heroes */
    if (gBattleTypeFlags & 0x80)
        return SaveGender();
#endif
    return Hero()[1];
}
#define HeroSide(pos)   (!(pos))            /* the partner of a tag battle stands at 2 */
#define HeroBackPal()   ((const u32 *) BackOf(HeroBack())[3])
#else
#ifndef CMA_BACKBASE
#define CMA_BACKBASE    0       /* the number of the hero's battle back, the heroine's is the next */
#endif
#define HeroBack()      (CMA_BACKBASE + Gender())
#define HeroSide(pos)   (!((pos) & 1))
#define HeroBackPal()   (((const u32 *const *) CMA_BACKPALS_OLD)[Gender() * 2])
#endif

#ifdef CMA_BACK_OLD
void CMA_SetTrainerBack(u16 id, u8 pos)
{
    ((void (*)(u16, u8)) (CMA_BACK_OLD | 1))(id, pos);
    if (HeroSide(pos) && id == HeroBack() && InBattleChar() >= 0) {
        struct Template *t = (struct Template *) CMA_TEMPLATE;
        t->images = (const void *) CMA_BACKIMGS;
        t->anims = (const void *) CMA_BACKANIMS;
    }
}
#endif
#endif

/* ROWE 2: the hero's battle picture depends on his outfit, and Character Mode already gives its own number instead. That number
 * is now the same for everybody (an entry of the picture tables that shows the tagged pictures). The colours, always asked for
 * through one function of ROWE's, are the character's; ROWE would also paint them in the outfit's colours. */
#ifdef CMA_BACKID
#define BackPal(c)  ((const u8 *) CMA_BACKPALS + (c) * 32)
#define LoadPal     ((void (*)(const void *, u16, u16)) (CMA_LOADPAL | 1))
static s32 BackChar(void)       /* -1 also without battle pictures */
{
    s32 c = InBattleChar();
    return c >= 0 && ((const u32 *) CMA_BACKS)[c * 5] ? c : -1;
}

/* ROWE's function first (it also fills the buffer the time of day is worked out from), then the colours as they are */
static void BackColours(s32 c, u16 offset, u16 size)
{
    ((void (*)(const void *, u16, u16)) (CMA_BACKPAL_OLD | 1))(BackPal(c), offset, size);
    LoadPal(BackPal(c), offset, size);
}

s32 CMA_BackId(void)
{
    return BackChar() >= 0 ? CMA_BACKID : -1;
}

void CMA_BackColours(const void *src, u16 offset, u16 size)
{
    if (src == (const void *) CMA_BACKPAL_KEY)      /* the colours of our own entry, nobody else's */
        BackColours(BackChar(), offset, size);
    else
        ((void (*)(const void *, u16, u16)) (CMA_BACKPAL_OLD | 1))(src, offset, size);
}

u8 CMA_BallColours(u8 slot)     /* the throw's own palette slot; 0 = the outfit's */
{
    s32 c = BackChar();
    if (c < 0)
        return 0;
    BackColours(c, 0x100 + slot * 16, 32);
    return 1;
}

/* in the Safari Zone: stands where `outfit = GetAvatarOutfit()` stood; the switch over it puts the picture's number in r6 */
#define TEXT2(x)    #x
#define TEXT(x)     TEXT2(x)
__attribute__((naked)) void CMA_SafariBack(void)
{
    asm("push {lr}\n bl CMA_BackId\n cmp r0, #0\n blt 1f\n movs r6, r0\n pop {r1}\n ldr r1, =" TEXT(CMA_SAFARI_ON) "+1\n bx r1\n"
        "1: pop {r1}\n mov lr, r1\n ldr r1, =" TEXT(CMA_OUTFIT) "+1\n bx r1\n .ltorg");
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
        if (src == HeroBackPal() && (c = InBattleChar()) >= 0)
            src = (const u32 *) (CMA_BACKPALS + c * 40);
    }
#ifdef CMA_FRONTS
    else if ((c = HeroFront(src)) >= 0 && FRONTPAL(c))
        src = FRONTPAL(c);
#endif
    ((void (*)(const u32 *, u16, u16)) (CMA_LCP_OLD | 1))(src, offset, size);
}
#endif

#ifdef CMA_HUEPAL_OLD       /* Elite Redux shifts the hue of a Pokemon by its personality; the Hall of Fame loads the hero's colours that way too */
void CMA_HuePal(const u32 *src, u16 offset, u16 size, u32 personality, u8 alpha)
{
    s32 c;
    if (!InBattle() && (c = HeroFront(src)) >= 0 && FRONTPAL(c))
        src = FRONTPAL(c);
    ((void (*)(const u32 *, u16, u16, u32, u8)) (CMA_HUEPAL_OLD | 1))(src, offset, size, personality, alpha);
}
#endif

#ifdef CMA_LP_OLD           /* ROWE 2 stores the trainers' colours uncompressed */
void CMA_LoadPalette(const void *src, u16 offset, u16 size)
{
    s32 c;
#ifdef CMA_HEROES
    if (InBattle()) {
        if (src == HeroBackPal() && (c = InBattleChar()) >= 0)
            src = (const u8 *) CMA_BACKPALS + c * 32;
    } else
#endif
    if (!InBattle() && (c = HeroFront(src)) >= 0 && FRONTPAL(c))
        src = FRONTPAL(c);
    ((void (*)(const void *, u16, u16)) (CMA_LP_OLD | 1))(src, offset, size);
}
#endif

/* The source ports (pokeemerald-expansion): the compiler has put the small functions into their callers, so what the hero's things
 * look like is decided where all pictures and all colours pass, by their address in the ROM. */
#ifdef CMA_UNPACK_OLD
#define OnMap(r)    ((r) >= 0 && !*(volatile u8 *) CMA_LINKED && !NewGame())
#define Raw(c)      ((const void *) ((const u8 *) CMA_BACKPALS + (c) * 32))
static const void *PlayerColours(const void *src)
{
    s32 g = SaveGender() ? 1 : 0, c;
    u32 a = (u32) src;
    if (a >> 25 != 4)
        return src;
    if (InBattle()) {
        if (a == (g ? CMA_BACKPAL_F : CMA_BACKPAL_M) && (c = InBattleChar()) >= 0 && ((const u32 *) CMA_BACKS)[c * 5])
            src = Raw(c);
        return src;
    }
    if (a == (g ? CMA_ICONPAL_F : CMA_ICONPAL_M) || a == (g ? CMA_HEADPAL_F : CMA_HEADPAL_M)) {     /* town map, Frontier Pass */
        c = Record();
        return OnMap(c) ? RecAt(c) + REC_PAL : src;
    }
    c = HeroFront(src);
    return c >= 0 && FRONTPAL(c) ? FRONTPAL(c) : src;
}

void CMA_LoadColours(const void *src, u16 offset, u16 size)
{
    ((void (*)(const void *, u16, u16)) (CMA_LP_ORIG | 1))(PlayerColours(src), offset, size);
}

void CMA_LoadColoursFast(const void *src, u16 offset, u16 size)
{
    ((void (*)(const void *, u16, u16)) (CMA_LPF_ORIG | 1))(PlayerColours(src), offset, size);
}

/* every compressed picture that is unpacked into RAM */
void CMA_Unpack(const void *src, u8 *dst)
{
    s32 c;
    if (!InBattle() && (c = HeroFront(src)) >= 0 && FRONT(c))
        src = FRONT(c);
    ((void (*)(const void *, void *)) (CMA_UNPACK_OLD | 1))(src, dst);
    if (src == (const void *) CMA_HEADS && (c = Record(), OnMap(c)))         /* both heads of the Frontier Pass */
        CpuSet(RecAt(c) + REC_ICON, dst + (SaveGender() ? 128 : 0), 32 | 0x4000000);
}

u16 CMA_LoadSheet(const struct Sheet *s)        /* the engine's function is LoadSpriteSheetWithOffset(sheet, 0) */
{
    struct Sheet t = *s;
    s32 r;
    if (t.data == (const void *) (SaveGender() ? CMA_ICONPIC_F : CMA_ICONPIC_M) && (r = Record(), OnMap(r)))
        t.data = RecAt(r) + REC_ICON;
    return ((u16 (*)(const struct Sheet *, u32)) (CMA_SHEETOFFSET | 1))(&t, 0);
}

/* a tag battle: the hero stands there with his front picture. An opponent may have the same one: only the first place is his */
void CMA_BattleFront(u16 id, u8 battler)
{
    s32 c = InBattleChar();
    struct Pal p;
    if (battler || id != CMA_FRONTBASE + Gender() || c < 0 || !FRONT(c) || !FRONTPAL(c)) {
        ((void (*)(u16, u8)) (CMA_BATTLEFRONT_OLD | 1))(id, battler);
        return;
    }
    LZ77Wram(FRONT(c), (*(void *const *const *) CMA_MONGFX)[1 + ((const u8 *) CMA_POSITIONS)[0]]);
    p.data = FRONTPAL(c);
    p.tag = CMA_FRONTTAG + Gender();
    ((u8 (*)(const struct Pal *)) (CMA_LSP | 1))(&p);
    ((void (*)(u16)) (CMA_TIMEMIX | 1))(0x100 + 16 * ((u8 (*)(const struct Pal *)) (CMA_LSP | 1))(&p));      /* the time of day */
}
#endif

#ifdef CMA_DPT_LAST         /* ROWE 2: written out, its beginning cannot be moved. Numbers after the last Pokemon show picture 0 */
void CMA_DecompressPicFromTable(const struct Sheet *src, void *buffer, s32 species)
{
    s32 c;
    const void *p = species > CMA_DPT_LAST ? ((const struct Sheet *) CMA_MONPICS)->data : src->data;
    if (!InBattle() && (c = HeroFront(src->data)) >= 0 && FRONT(c))
        p = FRONT(c);
    LZ77Wram(p, buffer);
}
#endif

#ifdef CMA_DPT_PLAIN        /* expansion: six instructions, written out */
void CMA_DecompressPicFromTable(const struct Sheet *src, void *buffer)
{
    s32 c;
    LZ77Wram(!InBattle() && (c = HeroFront(src->data)) >= 0 && FRONT(c) ? (const void *) FRONT(c) : src->data, buffer);
}
#endif

#ifdef CMA_DPT6_OLD         /* Ruby's has two arguments for the picture's height and a buffer it does not use (r3, gone) */
void CMA_DecompressPicFromTable2(const struct Sheet *src, u32 coords, u32 yOffset, void *unused, void *buffer, s32 species)
{
    s32 c;
    if (!InBattle() && (c = HeroFront(src->data)) >= 0 && FRONT(c))
        LZ77Wram(FRONT(c), buffer);
    else
        ((void (*)(const struct Sheet *, u32, u32, void *, void *, s32)) (CMA_DPT6_OLD | 1))(src, coords, yOffset, unused, buffer, species);
}

/* the trainer card: Ruby unpacks the picture straight into VRAM (the colours come through LoadCompressedPalette) */
void CMA_CardGfx(const void *src, void *dst)
{
    s32 c = HeroFront(src);
    LZ77Vram(c >= 0 && FRONT(c) ? (const void *) FRONT(c) : src, dst);
}
#endif

#ifdef CMA_DPT_OLD
u32 CMA_DecompressPicFromTable(const struct Sheet *src, void *buffer, s32 species)
{
    s32 c;
    if (!InBattle() && (c = HeroFront(src->data)) >= 0 && FRONT(c)) {
        LZ77Wram(FRONT(c), buffer);
        return 0;
    }
    return ((u32 (*)(const struct Sheet *, void *, s32)) (CMA_DPT_OLD | 1))(src, buffer, species);
}
#endif

/* ---------------------------------------------------------------- a tag battle (Emerald): the hero stands there with his front picture */
#ifdef CMA_PARTNER
void CMA_PartnerFront(u16 id, u8 battler)
{
    s32 c = InBattleChar();
    if (c < 0 || !FRONT(c) || !FRONTPAL(c)) {
        ((void (*)(u16, u8)) (CMA_PARTNER | 1))(id, battler);
        return;
    }
    LZ77Wram(FRONT(c), (*(void *const *const *) CMA_MONGFX)[1 + (((const u8 *) CMA_POSITIONS)[battler])]);
    {
        struct Pal p;
        p.data = FRONTPAL(c);
#ifdef CMA_HEROES
        p.tag = FrontOf(id)[4];
#else
        p.tag = ((const struct Pal *) CMA_FRONTPALS)[id].tag;
#endif
        ((u16 (*)(const struct Pal *)) (CMA_LCSP | 1))(&p);
    }
}
#endif

/* ---------------------------------------------------------------- Unbound's wardrobe: which battle back and which front picture
 * the hero wears is a variable (0 = the ordinary ones, and those are the chosen character's); skin, hair and clothes are coloured
 * after the colours were loaded, which must not happen to a character. */
#ifdef CMA_WORN_WALK
u16 CMA_BackVar(u16 var)
{
    return InBattleChar() >= 0 ? 0 : VarGet(var);
}

u16 CMA_FrontVar(u16 var)
{
    return !*(volatile u8 *) CMA_LINKED && Chosen() >= 0 ? 0 : VarGet(var);
}

/* the trainer card is a sprite there: its colours come through LoadCompressedObjectPalette */
void CMA_PicPal(const struct Sheet *src)
{
    struct Sheet s = *src;
    s32 c;
    if (!InBattle() && (c = HeroFront(src->data)) >= 0 && FRONTPAL(c))
        s.data = (const void *) FRONTPAL(c);
    ((void (*)(const struct Sheet *)) (CMA_PICPAL | 1))(&s);
}

void CMA_DyePicture(u32 at, u32 style)
{
    if (*(volatile u8 *) CMA_LINKED || (InBattle() ? InBattleChar() : Chosen()) < 0)
        ((void (*)(u32, u32)) (CMA_DYEPICTURE_OLD | 1))(at, style);
}

/* a person on the map or the head on the town map: his own colours stay */
void CMA_DyePerson(u32 at, u32 skin, u32 hair, u32 style)
{
    s32 r = Record(), i, k;
    if (r >= 0) {
        const struct { const u16 *data; u16 tag, pad; } *p = (const void *) CMA_PALTABLE;
        const u16 *now = (const u16 *) CMA_PLTT + at, *his[2];
        u16 tag = ((const u16 *const *) CMA_WALK)[Chosen()][1];
        while (p->tag != tag)
            p++;
        his[0] = p->data;
        his[1] = (const u16 *) (RecAt(r) + REC_PAL);
        for (k = 0; k < 2; k++) {
            for (i = 1; i < 16 && now[i] == his[k][i]; i++)
                ;
            if (i == 16)
                return;
        }
    }
    ((void (*)(u32, u32, u32, u32)) (CMA_DYE_OLD | 1))(at, skin, hair, style);
}

/* Unbound: the story gives the player another picture in the middle of a map (he sleeps, the camera walks alone, he gets up again).
 * The hero's costumes all have the same colours, so the engine leaves palette 0 alone; the character's are his own. Stands in the
 * place of the load the engine skips; r5 = the new graphics info, r6 = the object. */
#ifdef CMA_SETCOLOURS
__attribute__((used)) static void PlayerColours(const u8 *object, const struct Info *info)
{
    const struct { const u16 *data; u16 tag, pad; } *p = (const void *) CMA_PALTABLE;
    u16 *now = (u16 *) CMA_PLTT + 0x100, *shown = now + 0x200, tag = *(const u16 *) (info->b + 2);
    s32 i;
    if ((info->b[12] & 15) || object != (const u8 *) CMA_OBJECTS + ((const u8 *) CMA_AVATAR)[5] * 36 || Record() < 0)
        return;
    for (; p->tag != tag; p++)
        if (p->tag == 0x11FF)
            return;
    for (i = 1; i < 16 && now[i] == p->data[i]; i++)
        ;
    if (i == 16)
        return;
    for (i = 2; i < 16 && shown[i] == shown[1]; i++)
        ;
    if (i == 16) {                              /* faded out: he must not light up before the screen does */
        CpuSet(p->data, now, 16);
        return;
    }
    ((void (*)(u32, u32)) (CMA_SETCOLOURS | 1))(tag, 0);
    ((void (*)(u32, u32)) (CMA_DYETAG | 1))(0x100, tag);        /* the hero's in the player's own skin and hair, as on every map */
}

__attribute__((naked)) void CMA_PlayerColours(void)
{
    asm("mov r0, r6\n mov r1, r5\n ldr r3, =PlayerColours+1\n bx r3\n .ltorg");
}
#endif

/* the Elite Four picture's colours are unpacked by hand there */
void CMA_MugPalRaw(const void *src, void *buffer)
{
    s32 c = HeroFront(src);
    LZ77Wram(c >= 0 && FRONTPAL(c) ? (const void *) FRONTPAL(c) : src, buffer);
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
        CpuSet(RecAt(r) + REC_ICON, dst, 32 | 0x4000000);
    else
        LZ77Wram(src, dst);
}
#endif

#ifdef CMA_LSS
u16 CMA_IconSheet(struct Sheet *s)
{
    s32 r = Record();
    if (r >= 0)
        s->data = RecAt(r) + REC_ICON;
    return ((u16 (*)(const struct Sheet *)) (CMA_LSS | 1))(s);
}
#endif

u8 CMA_IconPal(struct Pal *p)
{
    s32 r = Record();
    if (r >= 0)
        p->data = RecAt(r) + REC_PAL;
    return ((u8 (*)(const struct Pal *)) (CMA_LSP | 1))(p);
}
#endif

/* ---------------------------------------------------------------- the picture that slides in before an Elite Four battle
 * CreateTrainerSprite's two loads: the hero's picture is asked for by table entry. */
#ifdef CMA_MUGPAL
void CMA_MugPal(const struct Pal *p, void *buffer)
{
    struct Pal q = *p;
    s32 c = HeroFront(p->data);
    if (c >= 0 && FRONTPAL(c))
        q.data = FRONTPAL(c);
    ((void (*)(const struct Pal *, void *)) (CMA_MUGPAL | 1))(&q, buffer);
}

void CMA_MugGfx(const struct Sheet *p, void *buffer)
{
    struct Sheet q = *p;
    s32 c = HeroFront(p->data);
    if (c >= 0 && FRONT(c))
        q.data = FRONT(c);
    ((void (*)(const struct Sheet *, void *)) (CMA_MUGGFX | 1))(&q, buffer);
}
#endif

#ifdef CMA_LOADPAL
#define LoadPalette ((void (*)(const void *, u16, u16)) (CMA_LOADPAL | 1))
#define TileStart   ((u16 (*)(u16)) (CMA_TILESTART | 1))
#define OBJPAL(n)   (0x100 + (n) * 16)
#define RecPal(r)   ((const u16 *) (RecAt(r) + REC_PAL))

/* ---------------------------------------------------------------- the end credits
 * The hero runs (FireRed) or rides (Emerald) through the credits as a big picture. The character does it at his size on the
 * map: his own frames in the middle of the 64x64 ones, `row` tiles from the top. */
static void Stage(const struct Img *im, u8 *frame, u32 row)
{
    u32 w = im->size / 128, i;                      /* tiles in a row */
    static const u32 zero = 0;
    CpuSet(&zero, frame, 512 | 0x5000000);
    if (im->data >> 24 == 0xCA)
        Draw(im->data, frame);
#ifdef CMA_PACKED
    else if (im->data >> 24 == 0xCB)
        PackDraw(im->data, frame, im->size, 0);
#endif
    else
        CpuSet((const void *) im->data, frame, im->size / 4 | 0x4000000);
    for (i = 0; i < 4; i++)
        CpuSet(frame + i * w * 32, frame + ((row + i) * 8 + 4 - w / 2) * 32, w * 8 | 0x4000000);
    CpuSet(&zero, frame, im->size / 4 | 0x5000000);
}

static u8 *Tiles(u16 tag)
{
    return (u8 *) 0x06010000 + TileStart(tag) * 32;
}
#endif

#ifdef CMA_RUNFRAMES
/* FireRed: the six pictures are loaded, their colours come next (hero or rival, the hero's by address) */
void CMA_CreditsPal(const void *src, u16 offset, u16 size)
{
    static const u8 run[6] = { CMA_RUNFRAMES };     /* entries of the walking image table */
    s32 r = Record(), k;
    if (r >= 0 && src == (const void *) (SaveGender() ? CMA_CREDPAL_F : CMA_CREDPAL_M)) {
        const struct Img *im = *(const struct Img *const *) (((const u32 *const *) CMA_WALK)[Chosen()] + 7);
        for (k = 0; k < 6; k++)
            Stage(im + run[k], Tiles(CMA_CREDTAG) + k * 2048, 4);
        src = RecPal(r);
#ifdef CMA_PALTABLE         /* some walking pictures are the hack's own: their colours, by tag */
        {
            const struct { const void *data; u16 tag, pad; } *p = (const void *) CMA_PALTABLE;
            u16 tag = ((const u16 *const *) CMA_WALK)[Chosen()][1];
            while (p->tag != tag)
                p++;
            src = p->data;
        }
#endif
    }
    LoadPalette(src, offset, size);
}

#ifdef CMA_CREDITS_JUMP     /* Unbound loads and colours them in a detour that ends at CMA_CREDITS_BACK */
u32 CMA_CreditsHero(const void *src, u32 offset, u32 size)
{
    if (Record() < 0 || src != (const void *) (SaveGender() ? CMA_CREDPAL_F : CMA_CREDPAL_M))
        return 0;
    CMA_CreditsPal(src, offset, size);
    return 1;
}

#define STR_(x) #x
#define STR(x)  STR_(x)
__attribute__((naked)) void CMA_CreditsDetour(void)
{
    asm("push {r0, r1, r2}\n"
        "bl   CMA_CreditsHero\n"
        "cmp  r0, #0\n"
        "pop  {r0, r1, r2}\n"
        "bne  1f\n"
        "ldr  r3, =" STR(CMA_CREDITS_JUMP) "\n"
        "bx   r3\n"
        "1:\n"
        "ldr  r3, =" STR(CMA_CREDITS_BACK) "\n"
        "bx   r3\n"
        ".ltorg\n");
}
#endif
#endif

#ifdef CMA_LSPS
#define PalSlot     ((u8 (*)(u16)) (CMA_PALSLOT | 1))
/* Emerald: all pictures are loaded, now their colours. The hero's seven and the rival's four pictures become the frames both
 * have on a bike on the map, and the separate bicycle goes. */
void CMA_CreditsPals(const struct Pal *pals)
{
    static const u8 ride[7] = { 7, 2, 8, 2, 2, 2, 2 };
    s32 r = Record(), g = SaveGender() ? 1 : 0, k;
    ((void (*)(const struct Pal *)) (CMA_LSPS | 1))(pals);
    if (r < 0)
        return;
    {
        const u8 *rival = ((const u8 *const *) CMA_GFXTABLE)[g ? CMA_RIVAL_M : CMA_RIVAL_F];
        const struct Img *im = *(const struct Img *const *) (rival + 0x1C);
        const struct Pal *p = (const struct Pal *) CMA_OWPALS;
        u8 *t = Tiles(CMA_CREDTAG + g), *u = Tiles(CMA_CREDTAG + !g);
        static const u32 zero = 0;
        for (k = 0; k < 7; k++) {
            struct Img hero;
            hero.data = 0xCA000000 | (CMA_RIDE + ride[k]);
            hero.size = 512;
            Stage(&hero, t + k * 2048, 3);
            if (k < 4)
                Stage(im + ride[k], u + k * 2048, 3);
        }
        CpuSet(&zero, Tiles(CMA_BICYCLETAG), CMA_BICYCLESIZE / 4 | 0x5000000);
        LoadPalette(RecPal(r), OBJPAL(PalSlot(CMA_CREDTAG + g)), 32);
        while (p->tag != *(const u16 *) (rival + 2))
            p++;
        LoadPalette(p->data, OBJPAL(PalSlot(CMA_CREDTAG + !g)), 32);
    }
}
#endif

/* ---------------------------------------------------------------- the head on the Frontier Pass's map */
#ifdef CMA_PASSHEAD
u16 CMA_PassHead(const struct Sheet *s)
{
    u16 at = ((u16 (*)(const struct Sheet *)) (CMA_PASSHEAD | 1))(s);
    s32 r = Record(), g = SaveGender() ? 1 : 0;
    if (r >= 0) {
        CpuSet(RecAt(r) + REC_ICON, Tiles(s->tag) + g * 128, 32 | 0x4000000);
        LoadPalette(RecPal(r), OBJPAL(PalSlot(s->tag + g)), 32);
    }
    return at;
}
#endif

/* ---------------------------------------------------------------- ROWE 2's cable car: the hero in his walking picture (the place that
 * makes the sprite needs all four registers; the picture's number is worked out again) */
#ifdef CMA_CABLE_M
u8 CMA_CableCarHero(u32 id, void *cb, s16 x, s16 y, u8 subpriority)
{
    u32 g = SaveGender() ? 1 : 0;
    return ((u8 (*)(u16, void *, s16, s16, u8)) (CMA_PSEUDO | 1))(Record() >= 0 ? (g ? CMA_WALK_F : CMA_WALK_M) : g ? CMA_CABLE_F : CMA_CABLE_M, cb, x, y, subpriority);
}
#endif

/* ---------------------------------------------------------------- the reflection in the water: the character's colours, paler */
#ifdef CMA_REFLECT
/* the tag the engine asks for: the walking picture's, or still the hero's (Elite Redux) */
#ifdef CMA_REFLECT_M
#define REFLECT_TAG     (SaveGender() ? CMA_REFLECT_F : CMA_REFLECT_M)
#else
#define REFLECT_TAG     (*(const u16 *) ((const u8 *) ((const u32 *const *) CMA_WALK)[Chosen()] + 2))
#endif
void CMA_PlayerReflection(u16 tag, u8 slot)
{
    s32 r = Record(), i, k;
    ((void (*)(u16, u8)) (CMA_REFLECT | 1))(tag, slot);
    if (r >= 0 && tag == REFLECT_TAG) {
        const u16 *p = RecPal(r);
        u16 pale[16];
        for (i = 0; i < 16; i++) {
            u32 v = 0;
            for (k = 0; k < 15; k += 5) {
                u32 c = p[i] >> k & 31;
                v |= (c + (31 - c) * 3 / 8) << k;
            }
            pale[i] = v;
        }
        LoadPalette(pale, OBJPAL(slot ? slot : 1), 32);
    }
}
/* ---------------------------------------------------------------- things painted with the hero's own colours (palette 0): the Pokemon
 * he surfs on, the bird that carries him, the warp arrow, "!" and "?". Palette 0 now holds the character's, so they get the hero's in
 * palette 1, the one for the player's reflection. */
#ifdef CMA_HEROPAL_M
#define SPR_PAL(s)    ((s)[5] >> 4)
#define Seen(s)       (((s)[0x3E] & 5) == 1)
#define WeatherPal    ((void (*)(u8)) (CMA_WEATHERPAL | 1))
#define HeroPal()     ((const u16 *) (SaveGender() ? CMA_HEROPAL_F : CMA_HEROPAL_M))

static u32 HeroPalLoaded(void)
{
    const u16 *p = HeroPal(), *q = (const u16 *) CMA_PLTT + OBJPAL(1);
    u32 i;
    for (i = 1; i < 16; i++)
        if (p[i] != q[i])
            return 0;
    return 1;
}

static void HeroColours(u8 *s)
{
    if (Record() < 0)
        return;
    if (!HeroPalLoaded()) {
        LoadPalette(HeroPal(), OBJPAL(1), 32);
        WeatherPal(1);
    }
    s[5] = (s[5] & 15) | 1 << 4;
}

#define CB(f)   ((void (*)(u8 *)) ((f) | 1))
void CMA_SurfBlob(u8 *s)  { HeroColours(s); CB(CMA_SURFBLOB_OLD)(s); }
void CMA_Emote(u8 *s)     { HeroColours(s); CB(CMA_EMOTE_OLD)(s); }
void CMA_BirdOut(u8 *s)   { HeroColours(s); CB(CMA_BIRDOUT_OLD)(s); }
void CMA_BirdIn(u8 *s)    { HeroColours(s); CB(CMA_BIRDIN_OLD)(s); }
void CMA_BirdNpc(u8 *s)   { HeroColours(s); CB(CMA_BIRDNPC_OLD)(s); }
#ifdef CMA_CRUMBLE_OLD
void CMA_Crumble(u8 *s)   { HeroColours(s); CB(CMA_CRUMBLE_OLD)(s); }    /* the ceiling of the Mirage Tower */
#endif
void CMA_Still(u8 *s)     { if (Seen(s)) HeroColours(s); }          /* had no function of its own */

/* as long as one of them needs palette 1 the reflection has the character's plain colours, then its pale ones again */
void CMA_Reflected(u8 *r)
{
    u8 *s = (u8 *) CMA_SPRITES;
    s32 i;
    CB(CMA_REFLECTED_OLD)(r);
    if (SPR_PAL(r) != 1 || Record() < 0 || !HeroPalLoaded())
        return;
    for (i = 0; i < 64; i++, s += 0x44)
        if (s != r && Seen(s) && SPR_PAL(s) == 1) {
            r[5] &= 15;
            return;
        }
    CMA_PlayerReflection(REFLECT_TAG, 1);
    WeatherPal(1);
}
#endif
#endif
#endif
