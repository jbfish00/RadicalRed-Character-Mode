/* Runs player_art.c's own drawing code on the PC: host_test <heads.bin> <poses.bin> <famno> <frames> <fix.bin> > frames */
#define HOST
#include "player_art.c"
#ifdef CMA_PACKED
#define STRIDE 2048         /* static_check.py lays the records out like this */
#else
#define STRIDE REC_SIZE
#endif
#include <stdio.h>
#include <stdlib.h>
int main(int c, char **v)
{
    static u8 rec[1 << 20], fam[1 << 20], fix[1 << 20]; static u32 out[128]; int frames = atoi(v[4]), famno = atoi(v[3]), r, k, n;
    FILE *f = fopen(v[1], "rb"); n = fread(rec, 1, sizeof rec, f) / STRIDE; f = fopen(v[2], "rb"); fread(fam, 1, sizeof fam, f); f = fopen(v[5], "rb"); fread(fix, 1, sizeof fix, f);
    for (r = 0; r < n; r++) for (k = 0; k < frames; k++) { CMA_Pose(out, rec + r * STRIDE, fam, frames, famno, k); CMA_Fix(out, (const u16 *) fix, n, frames, r, k); fwrite(out, 4, 128, stdout); }
    return 0;
}
