/* Track variants (2.0): changes the files of a track while the game reads them. Nothing is written to disk, nothing of the game is in here.

   c2py.py compiles this file into the table TRACK_MOD of tools/mhk2patch/track_mod.py (never edit that table by hand); track_host.py
   compiles it with HOST into a program of its own for the tests. Everything is position dependent only through "abs" targets, which
   emit_table fills in. No global variables. X_<address> = a function of the game, L_<label> = a routine of the patch.

   track_open(name, file) gets every file that the game has just opened. A file of a level whose track has a variant is read whole,
   changed in memory and given back as the game's own "file in memory" object (class at 0x59AA60, which it uses for the .txt files).

   What a variant is: a value per track. 0 = original, 1..N = built in (see builtin()), anything else = the hash of the name of a
   text file in data\tracks. The commands of such a file: docs/tracks.md. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define MAX_HILLS 64
#define MAX_RAMPS 32
#define MAX_TEXT 65536          /* bytes of a track file that count */

#ifdef HOST
void *host_alloc(u32 n);
void host_free(void *p);
#define ALLOC host_alloc
#define FREE host_free
#else
void *__cdecl X_5787D5(u32);            /* malloc */
void __cdecl X_5787DA(void *);          /* operator delete = free */
#define ALLOC X_5787D5
#define FREE X_5787DA
#endif

typedef struct { float x, z, r, h; } Hill;
/* a slope that leads up to an edge: as high as the edge from (x1 y1 z1) to (x2 y2 z2), at the distance len lower by fall. It raises the ground
   below it, if that is not lower by more than deep. */
typedef struct { float x1, y1, z1, x2, y2, z2, len, fall, deep; int side; } Ramp;

typedef struct {
    int level;                          /* 1..8 */
    int reverse, mirror;
    float k;                            /* height, 1 = as it is */
    float lo, hi;                       /* the most a hill lowers and raises */
    int gravity;                        /* percent, 0 = not set */
    int nhills;
    Hill hill[MAX_HILLS];
    int nramps;
    float rise;                         /* the most a ramp raises */
    Ramp ramp[MAX_RAMPS];
    const char *text, *end;             /* the track file's commands */
} Shape;

typedef struct { u8 *p; const Shape *s; int rigid, sky; int nframes; float (*ltm)[12]; int *atomic_frame; int ngeo, geo; int worldflags; } Out;

/* ---------- small helpers ---------- */

#ifdef HOST
#include <string.h>
#define copy(d, s, n) memcpy(d, s, n)
#define clear(d, n) memset(d, 0, n)
#else
void __stosb(u8 *, u8, u32);
void __movsb(u8 *, const u8 *, u32);
#pragma intrinsic(__stosb, __movsb)
#define copy(d, s, n) __movsb((u8 *)(d), (const u8 *)(s), n)
#define clear(d, n) __stosb((u8 *)(d), 0, n)
#endif

static int lower(int c) { return c >= 'A' && c <= 'Z' ? c + 32 : c; }
static int length(const char *s) { int n = 0; while (s[n]) n++; return n; }

/* text a starts with b, upper and lower case alike */
static int starts(const char *a, const char *b) {
    for (; *b; a++, b++) if (lower(*a) != lower(*b)) return 0;
    return 1;
}

static float root(float x) {
#ifdef HOST
    float sqrtf(float); return sqrtf(x);
#else
    __asm { fld x
            fsqrt
            fstp x }
    return x;
#endif
}

static int nearest(float x) {
#ifdef HOST
    long lrintf(float); return (int)lrintf(x);
#else
    int i;
    __asm { fld x
            fistp i }
    return i;
#endif
}

/* the whole number below */
static int whole(float x) { int i = nearest(x); return (float)i > x ? i - 1 : i; }

static float within(float v, float a, float b) { return v < a ? a : v > b ? b : v; }

/* ---------- the shape: a point, a normal ---------- */

static float lift(const Shape *s, float x, float z, float *gx, float *gz) {
    float sum = 0, a = 0, b = 0;
    int i;
    for (i = 0; i < s->nhills; i++) {
        const Hill *h = &s->hill[i];
        float dx = x - h->x, dz = z - h->z, r2 = h->r * h->r, u = 1 - (dx * dx + dz * dz) / r2;
        if (u > 0) {
            sum += h->h * u * u;
            a -= 4 * h->h * u * dx / r2;
            b -= 4 * h->h * u * dz / r2;
        }
    }
    if (gx) *gx = a, *gz = b;
    return sum;
}

/* the height that the ramps give a point, before the hills; its slope in *gx *gz if a ramp raised it */
static float ramps(const Shape *s, const float *p, float *gx, float *gz, int *raised) {
    float y = p[1];
    int i;
    *raised = 0;
    for (i = 0; i < s->nramps; i++) {
        const Ramp *r = &s->ramp[i];
        float ex = r->x2 - r->x1, ez = r->z2 - r->z1, t = ex * ex + ez * ez, dx, dz, d, l;
        t = t > 0 ? within(((p[0] - r->x1) * ex + (p[2] - r->z1) * ez) / t, 0, 1) : 0;
        dx = p[0] - r->x1 - t * ex, dz = p[2] - r->z1 - t * ez;
        d = root(dx * dx + dz * dz);
        l = r->y1 + t * (r->y2 - r->y1) - r->fall * d / r->len;
        if (r->side && ex * dz - ez * dx < 0) continue;
        if (d >= r->len || y >= l || p[1] < l - r->deep) continue;
        y = l;
        *raised = 1;
        *gx = *gz = 0;
        if (d > 0) *gx = -r->fall / r->len * dx / d, *gz = -r->fall / r->len * dz / d;
    }
    return y;
}

static void point(const Shape *s, float *p) {
    float a, b;
    int raised;
    p[1] = (ramps(s, p, &a, &b, &raised) + lift(s, p[0], p[2], 0, 0)) * s->k;
    if (s->mirror) p[0] = -p[0];
}

/* a thing that stands on the ground or floats just above it: it keeps its distance to the ground */
#define ABOVE 1.5f
static void stand(const Shape *s, float *p) { p[1] -= ABOVE, point(s, p), p[1] += ABOVE; }

/* n at the point p (before the change); it keeps its length */
static void normal(const Shape *s, const float *p, float *n) {
    float gx, gz, l, was = root(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]);
    int raised;
    ramps(s, p, &gx, &gz, &raised);
    if (raised && n[1] > 0.5f * was) n[0] = -gx * n[1], n[2] = -gz * n[1];
    lift(s, p[0], p[2], &gx, &gz);
    n[0] -= n[1] * gx;
    n[2] -= n[1] * gz;
    n[1] /= s->k;
    l = root(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]);
    if (l > 0) l = was / l, n[0] *= l, n[1] *= l, n[2] *= l;
    if (s->mirror) n[0] = -n[0];
}

static float high(const Shape *s, float y) { return (y + s->hi) * s->k; }
static float low(const Shape *s, float y) { return (y + s->lo) * s->k; }

/* a box given by its corners: the largest and the smallest one */
static void box(const Shape *s, float *mx, float *mn) {
    mx[1] = high(s, mx[1]);
    mn[1] = low(s, mn[1]);
    if (s->mirror) { float t = mx[0]; mx[0] = -mn[0]; mn[0] = -t; }
}

/* a turn seen in the mirror, as x y z w */
static void mirror_turn(float *q) { q[1] = -q[1]; q[2] = -q[2]; }

/* ---------- RenderWare files ---------- */

static u32 get(const u8 *p) { return *(const u32 *)p; }

static u8 *put(Out *o, const void *src, u32 n) { u8 *p = o->p; copy(p, src, n); o->p += n; return p; }

/* the indices of the materials' meshes: a strip or a list, turned round for a mirrored picture */
static void binmesh(Out *o, const u8 *b, u32 size) {
    u32 flags = get(b), n = get(b + 4), i, k, total = 0;
    u32 *head = (u32 *)put(o, b, 12);
    const u8 *e = b + size;
    b += 12;
    for (i = 0; i < n && b + 8 <= e; i++) {
        u32 cnt = get(b), *h = (u32 *)put(o, b, 8), *src = (u32 *)(b + 8), *d = (u32 *)o->p;
        if (!o->s->mirror || !cnt) {
            copy(d, src, 4 * cnt);
        } else if (flags & 1) {
            /* a strip read backwards is turned round if its length is odd; an even one gets its first corner twice */
            if (!(cnt & 1)) *d++ = src[cnt - 1], h[0]++, o->p += 4;
            for (k = 0; k < cnt; k++) d[k] = src[cnt - 1 - k];
        } else {
            for (k = 0; k + 2 < cnt; k += 3) d[k] = src[k], d[k + 1] = src[k + 2], d[k + 2] = src[k + 1];
        }
        total += h[0];
        o->p += 4 * cnt;
        b += 8 + 4 * cnt;
    }
    head[2] = total;
}

/* the tree that finds the triangles of a sector: two halves per node, each with axis, number of triangles (FF: a node), index, border */
/* The game takes a node that lies wholly inside its search as one run of the list, from its leftmost leaf to its rightmost one: so after the
   halves have changed places, the list is written anew in the order of the leaves. */
static u32 leaves(u8 *nodes, u32 n, u32 i, const u16 *from, u16 *to, u32 cnt, u32 at, int deep) {
    int h, k;
    for (h = 0; h < 2; h++) {
        u8 *q = nodes + 16 * i + 8 * h;
        u32 first = *(u16 *)(q + 2);
        if (q[1] == 0xFF) {
            if (first < n && deep < 64) at = leaves(nodes, n, first, from, to, cnt, at, deep + 1);
            continue;
        }
        if (first + q[1] > cnt || at + q[1] > cnt) return at;
        *(u16 *)(q + 2) = (u16)at;
        for (k = 0; k < q[1]; k++) to[at++] = from[first + k];
    }
    return at;
}

static void colltree(Out *o, const u8 *b, u32 size) {
    u8 *p = put(o, b, size);
    const Shape *s = o->s;
    u32 i, n;
    if (size < 64 || get(p + 4) != 0x2C) return;
    box(s, (float *)(p + 44), (float *)(p + 32));
    n = get(p + 60);
    p += 64;
    if (64 + 16 * n > size) return;
    for (i = 0; i < n; i++, p += 16) {
        float *l = (float *)(p + 4), *r = (float *)(p + 12);
        if ((p[0] & 12) == 4) {
            *l = high(s, *l);
            *r = low(s, *r);
        } else if (!(p[0] & 12) && s->mirror) {
            /* the halves change places: what was right of the border is now left of it */
            u32 a = get(p), c = get(p + 8);
            float v = *l;
            *(u32 *)p = (c & ~0xFF) | (a & 0xFF);
            *(u32 *)(p + 8) = (a & ~0xFF) | (c & 0xFF);
            *l = -*r;
            *r = -v;
        }
    }
    i = get(p - 16 * n - 64 + 56);
    if (s->mirror && n && 64 + 16 * n + 2 * i <= size) leaves(p - 16 * n, n, 0, (const u16 *)(b + 64 + 16 * n), (u16 *)p, i, 0, 0);
}

static void chunk(Out *o, const u8 **pp, const u8 *end);

static void children(Out *o, const u8 *b, const u8 *e) {
    while (b + 12 <= e) chunk(o, &b, e);
}

/* rotation (3 rows) and place of a frame: v * m */
static void turn(const float *v, const float *m, float *r) {
    int i;
    float t[3];
    for (i = 0; i < 3; i++) t[i] = v[0] * m[i] + v[1] * m[3 + i] + v[2] * m[6 + i];
    for (i = 0; i < 3; i++) r[i] = t[i];
}

static void mirror_matrix(float *m, int row) {      /* row = floats per row; rows x y z place */
    m[1] = -m[1], m[2] = -m[2];
    m[row] = -m[row], m[2 * row] = -m[2 * row], m[3 * row] = -m[3 * row];
}

static void framelist(Out *o, const u8 *b, u32 size) {
    u8 *p = put(o, b, size);
    int n = (int)get(p), i, k;
    for (i = 0, p += 4; i < n; i++, p += 56) {
        float *m = (float *)p;
        if (o->rigid) {
            if (!i) m[10] = (m[10] + lift(o->s, m[9], m[11], 0, 0)) * o->s->k;
            if (o->s->mirror) mirror_matrix(m, 3);
        } else {
            for (k = 0; k < 12; k++) m[k] = (float)(k < 9 && k % 4 == 0);
        }
    }
}

/* the points of a model: in the world's places if it stands still (its frames then become empty), else only mirrored */
static void geometry(Out *o, const u8 *b, u32 size, const float *ltm) {
    u8 *p = put(o, b, size), *e = p + size;
    u32 flags = *(u16 *)p, sets = p[2], nt = get(p + 4), nv = get(p + 8), i;
    const Shape *s = o->s;
    float *v, *n, *sphere, mx[3], mn[3], far2 = 0;
    int k;
    if (p[3]) return;
    p += 16;
    if (flags & 8) p += 4 * nv;
    if (!sets) sets = flags & 0x80 ? 2 : flags & 4 ? 1 : 0;
    p += 8 * sets * nv;
    if (p + 8 * nt + 24 > e) return;
    if (s->mirror) for (i = 0; i < nt; i++) { u16 *t = (u16 *)(p + 8 * i), c = t[0]; t[0] = t[1]; t[1] = c; }
    p += 8 * nt;
    sphere = (float *)p;
    if (!get(p + 16) || p + 24 + 12 * nv > e) return;
    v = (float *)(p + 24);
    n = get(p + 20) && (u8 *)(v + 6 * nv) <= e ? v + 3 * nv : 0;
    for (i = 0; i < nv; i++, v += 3) {
        float w[3];
        if (o->rigid) {
            if (s->mirror) v[0] = -v[0];
            if (n && s->mirror) n[0] = -n[0];
        } else {
            turn(v, ltm, w);
            for (k = 0; k < 3; k++) v[k] = w[k] + ltm[9 + k];
            if (n) turn(n, ltm, n), normal(s, v, n);
            point(s, v);
        }
        if (n) n += 3;
        for (k = 0; k < 3; k++) {
            if (!i || v[k] > mx[k]) mx[k] = v[k];
            if (!i || v[k] < mn[k]) mn[k] = v[k];
        }
    }
    if (!nv) return;
    for (k = 0; k < 3; k++) sphere[k] = (mx[k] + mn[k]) / 2, far2 += (mx[k] - sphere[k]) * (mx[k] - sphere[k]);
    sphere[3] = root(far2);
}

/* the bones of an animated model; nv = its points, from the geometry before */
static void skin(Out *o, const u8 *b, u32 size, u32 nv) {
    u8 *p = put(o, b, size);
    u32 n = p[0], at = 4 + p[1] + 20 * nv, i;
    if (!o->s->mirror || at + 64 * n > size) return;
    for (i = 0; i < n; i++) mirror_matrix((float *)(p + at + 64 * i), 4);
}

static void sector(Out *o, const u8 *b, u32 size) {
    u8 *p = put(o, b, size), *t = p + size;
    u32 nt = get(p + 4), nv = get(p + 8), i;
    const Shape *s = o->s;
    float *v = (float *)(p + 44);
    signed char *n = (signed char *)(v + 3 * nv);
    int k;
    box(s, (float *)(p + 24), (float *)(p + 12));
    for (i = 0; i < nv; i++, v += 3, n += 4) {
        if (o->worldflags & 0x10) {
            float w[3];
            for (k = 0; k < 3; k++) w[k] = (float)n[k];
            normal(s, v, w);
            for (k = 0; k < 3; k++) n[k] = (signed char)nearest(within(w[k], -128, 127));
        }
        point(s, v);
    }
    if (s->mirror) for (i = 0, t -= 8 * nt; i < nt; i++, t += 8) { u16 c = *(u16 *)t; *(u16 *)t = *(u16 *)(t + 2); *(u16 *)(t + 2) = c; }
}

static void clump(Out *o, const u8 *b, const u8 *e);

static void chunk(Out *o, const u8 **pp, const u8 *end) {
    const u8 *b = *pp + 12, *e, *q;
    u32 type = get(*pp), size = get(*pp + 4);
    u8 *h;
    e = b + size > end ? end : b + size;
    size = e - b;
    *pp = e;
    h = put(o, b - 12, 12);
    switch (type) {
    case 0x0B: {                                                       /* World */
        float *f;
        u32 n = get(b + 4);
        o->worldflags = get(b + 12 + 0x24);
        f = (float *)put(o, b, 12 + n);
        if (n >= 64) box(o->s, f + 3 + 10, f + 3 + 13);
        children(o, b + 12 + n, e);
        break;
    }
    case 0x0A: {                                                       /* plane: kind, value, left, right, border left, right */
        u32 *f = (u32 *)put(o, b, 12 + 24) + 3, t;
        float *g = (float *)f, v;
        b += 36;
        q = b + 12 + get(b + 4);
        if (f[0] == 4) {
            g[1] = (g[1] + (o->s->lo + o->s->hi) / 2) * o->s->k;
            g[4] = high(o->s, g[4]);
            g[5] = low(o->s, g[5]);
        }
        if (!f[0] && o->s->mirror) {
            t = f[2], f[2] = f[3], f[3] = t;
            v = g[4], g[4] = -g[5], g[5] = -v, g[1] = -g[1];
            children(o, q, e);
            children(o, b, q);
        } else {
            children(o, b, e);
        }
        break;
    }
    case 0x09: {                                                       /* a part of the world: struct, extension */
        u32 n = get(b + 4);
        put(o, b, 12);
        sector(o, b + 12, n);
        children(o, b + 12 + n, e);
        break;
    }
    case 0x10: clump(o, b, e); break;
    case 0x0E: {                                                       /* frames */
        u32 n = get(b + 4);
        put(o, b, 12);
        framelist(o, b + 12, n);
        put(o, b + 12 + n, e - b - 12 - n);
        break;
    }
    case 0x1A: {                                                       /* geometries */
        u32 n = get(b + 4);
        put(o, b, 12 + n);
        children(o, b + 12 + n, e);
        break;
    }
    case 0x0F: {                                                       /* one of them: struct, materials, extension */
        u32 n = get(b + 4);
        put(o, b, 12);
        geometry(o, b + 12, n, o->ltm[o->geo < o->ngeo ? o->atomic_frame[o->geo] : 0]);
        o->geo++;
        o->nframes = (int)get(b + 12 + 8);                             /* its points, for skin() */
        children(o, b + 12 + n, e);
        break;
    }
    case 0x03: children(o, b, e); break;
    case 0x50E: if (size >= 12) { binmesh(o, b, size); break; } put(o, b, size); break;
    case 0x11D: colltree(o, b, size); break;
    case 0x116: if (size > 4) { skin(o, b, size, o->nframes); break; } put(o, b, size); break;
    default: put(o, b, size);
    }
    *(u32 *)(h + 4) = (u32)(o->p - h - 12);
}

/* does the file hold a skin: an animated model */
static int has_skin(const u8 *b, const u8 *e) {
    while (b + 12 <= e) {
        u32 t = get(b), n = get(b + 4);
        if (t == 0x116 || ((t == 0x10 || t == 0x1A || t == 0x0F || t == 3) && has_skin(b + 12, b + 12 + n))) return 1;
        b += 12 + n;
    }
    return 0;
}

static void clump(Out *o, const u8 *b, const u8 *e) {
    const u8 *q;
    int nf = 0, ng = 0, i, k;
    for (q = b; q + 12 <= e; q += 12 + get(q + 4)) {
        if (get(q) == 0x0E) {                                          /* every frame's place in the world */
            const float *m = (const float *)(q + 28);
            nf = (int)get(q + 24);
            o->ltm = ALLOC(48 * (nf + 1));
            for (i = 0; i < nf; i++, m += 14) {
                int up = ((const int *)m)[12];
                float *w = o->ltm[i];
                for (k = 0; k < 12; k++) w[k] = m[k];
                if (up >= 0 && up < i) {
                    const float *u = o->ltm[up];
                    for (k = 0; k < 4; k++) turn(w + 3 * k, u, w + 3 * k);
                    for (k = 0; k < 3; k++) w[9 + k] += u[9 + k];
                }
            }
        } else if (get(q) == 0x1A) {
            ng = (int)get(q + 24);
            o->atomic_frame = ALLOC(4 * (ng + 1));
            for (i = 0; i <= ng; i++) o->atomic_frame[i] = 0;
        } else if (get(q) == 0x14) {
            u32 f = get(q + 24), g = get(q + 28);
            if (g < (u32)ng && f < (u32)nf) o->atomic_frame[g] = (int)f;
        }
    }
    o->ngeo = ng;
    o->geo = 0;
    if (nf && ng) {
        children(o, b, e);
    } else if (nf) {                                                   /* a camera: no geometry */
        children(o, b, e);
    } else {
        put(o, b, e - b);
    }
    if (nf) FREE(o->ltm);
    if (o->atomic_frame) FREE(o->atomic_frame);
    o->atomic_frame = 0;
}

/* an animation: time, turn x y z w, place, frame before */
static void animation(Out *o, const u8 *b, u32 size, int camera) {
    float *f = (float *)put(o, b, size);
    u32 i, n;
    if (size < 32 || ((u32 *)f)[4] != 1) return;
    n = ((u32 *)f)[5];
    if (32 + 36 * n > size) return;
    for (i = 0, f += 8; i < n; i++, f += 9) {
        if (camera) f[6] *= o->s->k;
        if (o->s->mirror) f[2] = -f[2], f[3] = -f[3], f[5] = -f[5];
    }
}

/* the edge of the road: points */
static void spline(Out *o, const u8 *b, u32 size) {
    u8 *p = put(o, b, size);
    u32 n = get(p + 44), i;
    if (52 + 12 * n > size) return;
    for (i = 0; i < n; i++) point(o->s, (float *)(p + 52 + 12 * i));
}

#define F_SKY 1
#define F_CAMERA 2
#define F_DROP 4

/* a RenderWare file; the room at out must be size + size / 8 + 64 KB. -> its new size */
static u32 model(const Shape *shape, const u8 *in, u32 size, u8 *out, int kind) {
    Shape flat;
    Out o;
    const u8 *b = in, *e = in + size;
    clear(&o, sizeof o);
    o.p = out;
    o.s = shape;
    if (kind & F_SKY) {
        clear(&flat, sizeof flat);
        flat.k = 1, flat.mirror = shape->mirror;
        o.s = &flat;
    }
    if (kind & F_DROP) {                /* the planes that catch karts stay below the ramps */
        flat = *shape;
        flat.nramps = 0;
        o.s = &flat;
    }
    o.rigid = (kind & F_CAMERA) || has_skin(in, e);
    while (b + 12 <= e) {
        u32 t = get(b), n = get(b + 4);
        if (t == 0x1B || t == 0x0C) {
            if (b + 12 + n > e) break;
            if (t == 0x1B) animation(&o, b, n + 12, kind & F_CAMERA);
            else spline(&o, b, n + 12);
            b += 12 + n;
        } else {
            chunk(&o, &b, e);
        }
    }
    put(&o, b, e - b);
    return (u32)(o.p - out);
}

/* ---------- text: reading ---------- */

typedef struct { const char *p; int n; } Word;

static const char *eol(const char *p, const char *e) { while (p < e && *p != '\n') p++; return p; }

/* the next word of a line, without its quotation marks; n = 0: none */
static Word word(const char **pp, const char *e) {
    const char *p = *pp;
    Word w;
    while (p < e && (*p == ' ' || *p == '\t' || *p == '\r')) p++;
    if (p < e && *p == '"') {
        w.p = ++p;
        while (p < e && *p != '"') p++;
        w.n = (int)(p - w.p);
        if (p < e) p++;
    } else {
        w.p = p;
        while (p < e && *p != ' ' && *p != '\t' && *p != '\r') p++;
        w.n = (int)(p - w.p);
    }
    *pp = p;
    return w;
}

static int same(Word a, Word b) {
    int i;
    if (a.n != b.n) return 0;
    for (i = 0; i < a.n; i++) if (a.p[i] != b.p[i]) return 0;
    return 1;
}

static int is(Word a, const char *s) { return a.n == length(s) && starts(a.p, s); }

static float number(Word w) {
    const char *p = w.p, *e = w.p + w.n;
    float v = 0, f = 1, sign = 1;
    if (p < e && (*p == '-' || *p == '+')) { if (*p == '-') sign = -1; p++; }
    while (p < e && *p >= '0' && *p <= '9') v = v * 10 + (float)(*p++ - '0');
    if (p < e && *p == '.') for (p++; p < e && *p >= '0' && *p <= '9'; p++) f /= 10, v += f * (float)(*p - '0');
    return sign * (v < 1000000 ? v : 1000000);       /* (the square of a place must stay a number) */
}

static float next_number(const char **pp, const char *e) { return number(word(pp, e)); }

/* ---------- text: writing ---------- */

typedef struct { char *p, *end; } Text;

static void add(Text *t, const char *s, int n) { while (n-- > 0 && t->p < t->end) *t->p++ = *s++; }
static void adds(Text *t, const char *s) { add(t, s, length(s)); }

static void addi(Text *t, u32 v, int digits) {
    char b[12];
    int n = 0;
    do { b[n++] = (char)('0' + v % 10); v /= 10; } while (v || n < digits);
    while (n--) add(t, b + n, 1);
}

static void addf(Text *t, float v) {
    u32 n, part;
    if (v < 0) adds(t, "-"), v = -v;
    n = (u32)whole(v);
    part = (u32)nearest((v - (float)(int)n) * 1000000);
    if (part >= 1000000) part = 0, n++;
    addi(t, n, 1);
    adds(t, ".");
    addi(t, part, 6);
}

static void addfs(Text *t, const float *v, int n) { int i; for (i = 0; i < n; i++) adds(t, " "), addf(t, v[i]); }

/* ---------- a track file ---------- */

/* the ramp behind the last one is filled in: it counts from now on */
static void add_ramp(Shape *s) {
    Ramp *r = &s->ramp[s->nramps++];
    r->side = r->len < 0;                /* a negative length: on one side of the edge only, for a jump over a gap */
    if (r->side) r->len = -r->len;
    r->len = within(r->len, 1, 500), r->fall = within(r->fall, 0, 200), r->deep = within(r->deep, 0, 200);
    if (r->deep > s->rise) s->hi += r->deep - s->rise, s->rise = r->deep;
}

/* Edges that the original road drops from are walls for a kart that comes from the other side: a ramp up to each one.
   Track, then x1 y1 z1 x2 y2 z2 len fall deep in 1/10 (track_tool.py drops: what is left of them). */
static void other_way_ramps(Shape *s) {
    static const short t[][10] = {
        {2, -1680, 84, -80, -1650, 84, 170, 120, 16, 120},
        {2, -110, 40, 1570, -200, 40, 1695, 70, 10, 60},
        {3, 2680, 64, 1135, 2840, 64, 1145, 70, 17, 140},
        {4, 535, 52, 2990, 542, 52, 2870, 240, 68, 120},
        {5, 1170, 41, 919, 1280, 34, 923, 234, 70, 80},
        {6, 130, 526, -1970, 130, 526, -2170, 250, 60, 100},
        {7, -670, 790, 1870, -330, 780, 1870, 220, 160, 200},
        {7, -3490, 773, 975, -3400, 773, 975, 210, 75, 100},
        {7, -3310, 706, 800, -3300, 706, 600, 300, 105, 130},
        {8, 2247, 59, 2143, 2308, 56, 2232, 170, 49, 60},
        {8, -2370, 95, -1080, -2340, 95, -820, -400, 70, 100},
    };
    int i, k;
    for (i = 0; i < (int)(sizeof t / sizeof *t) && s->nramps < MAX_RAMPS; i++) {
        float *f = &s->ramp[s->nramps].x1;
        if (t[i][0] != s->level) continue;
        for (k = 0; k < 9; k++) f[k] = (float)t[i][k + 1] / 10;
        add_ramp(s);
    }
}

/* reads the commands that are numbers; the others stay text and are looked up when objects.txt is read */
static void parse(Shape *s) {
    const char *p = s->text, *l, *q;
    for (; p < s->end; p = l + 1) {
        Word c;
        l = eol(p, s->end);
        q = p;
        c = word(&q, l);
        if (is(c, "reverse")) s->reverse = 1;
        else if (is(c, "mirror")) s->mirror = 1;
        else if (is(c, "height")) s->k = within(next_number(&q, l), 25, 400) / 100;
        else if (is(c, "gravity")) s->gravity = nearest(within(next_number(&q, l), 25, 300));
        else if (is(c, "hill") && s->nhills < MAX_HILLS) {
            Hill *h = &s->hill[s->nhills];
            h->x = next_number(&q, l), h->z = next_number(&q, l);
            h->r = within(next_number(&q, l), 1, 2000), h->h = within(next_number(&q, l), -200, 200);
            if (h->h > 0) s->hi += h->h; else s->lo += h->h;
            s->nhills++;
        }
        else if (is(c, "ramp") && s->nramps < MAX_RAMPS) {
            Ramp *r = &s->ramp[s->nramps];
            float *f = &r->x1;
            int i;
            for (i = 0; i < 9; i++) f[i] = next_number(&q, l);
            add_ramp(s);
        }
    }
    if (s->reverse) other_way_ramps(s);
}

/* "set" or "remove" for the object called name: its rest of the line in *rest, or 0. from = where to go on looking */
static const char *command(const Shape *s, const char *from, const char *what, Word name, const char **rest) {
    const char *p = from ? from : s->text, *l, *q;
    if (!p || !name.n) return 0;
    for (; p < s->end; p = l + 1) {
        l = eol(p, s->end);
        q = p;
        if (is(word(&q, l), what) && same(word(&q, l), name)) { *rest = q; return l < s->end ? l + 1 : s->end; }
    }
    return 0;
}

/* the value that the track file sets for this key of the object, or 0 */
static const char *setting(const Shape *s, Word name, Word key, const char **end) {
    const char *from = 0, *q, *found = 0;
    while ((from = command(s, from, "set", name, &q)) != 0) {
        const char *l = eol(q, s->end);
        if (same(word(&q, l), key)) {
            while (q < l && *q == ' ') q++;
            while (l > q && (l[-1] == '\r' || l[-1] == ' ')) l--;
            found = q, *end = l;
        }
    }
    return found;
}

/* the word at p (after spaces, to *e) is a number, or a text in quotes that begins with one? */
static int numeric(const char *p, const char *e) {
    if (p < e && *p == '"') {
        if (e - p < 3 || e[-1] != '"') return 0;
        p++;
    }
    if (p < e && *p == '-') p++;
    if (p < e && *p == '.') p++;
    return p < e && *p >= '0' && *p <= '9';
}

/* The value v..ve of the game with the numbers of a "set" command in their places. The game reads as many as it expects: what the command
   leaves out, or what is no number, stays as it was. -> the length in b */
static int merged(char *b, int room, const char *v, const char *ve, const char *set, const char *se) {
    Text t;
    t.p = b, t.end = b + room;
    for (;;) {
        const char *a, *c;
        while (v < ve && *v == ' ') v++;
        while (set < se && *set == ' ') set++;
        if (v >= ve) break;
        a = v, c = set;
        word(&v, ve), word(&set, se);
        adds(&t, " ");
        if (c < set && numeric(a, v) && numeric(c, set) && (*a == '"') == (*c == '"')) add(&t, c, (int)(set - c)); else add(&t, a, (int)(v - a));
    }
    return (int)(t.p - b);
}

/* a place, an orientation or the like in a line of objects.txt or display.txt: the same in the changed track */
static int placed(const Shape *s, Text *t, Word top, Word key, int indent, const char *v, const char *e) {
    float f[4];
    int n = 0;
    Word w;
    const char *q = v;
    if (indent > 8) return 0;
    if (is(key, "parameters")) {
        /* an area that puts karts somewhere else: "x y z heading", the heading in degrees from +x to -z */
        const char *a = q;
        while (a < e && *a != '"') a++;
        for (a++; n < 4 && (w = word(&a, e)).n; n++) f[n] = number(w);
        if (n < 4) return 0;
        stand(s, f);
        if (s->mirror) f[3] = 180 - f[3];
        if (s->reverse) f[3] += 180;
        if (f[3] > 180) f[3] -= 360;
        adds(t, " \""), addf(t, f[0]), addfs(t, f + 1, 3), adds(t, "\"");
        return 1;
    }
    for (; n < 4 && (w = word(&q, e)).n; n++) f[n] = number(w);
    if (n == 3 && (is(key, "position") || is(key, "start position") || is(key, "base position"))) {
        if (f[0] == 0 && f[1] == 0 && f[2] == 0) return 0;         /* the model itself is in its place */
        if (top.n && (starts(top.p, "PowerUpElement") || starts(top.p, "RigidBodyElement"))) stand(s, f);
        else point(s, f);
    } else if (n == 4 && (is(key, "rotation") || is(key, "start rotation") || is(key, "base rotation") || is(key, "orientation"))) {
        if (!s->mirror) return 0;
        f[2] = -f[2], f[3] = -f[3];                                 /* w x y z */
    } else if (n == 3 && is(key, "size")) {
        f[1] *= s->k > 1 ? s->k : 1;
    } else {
        return 0;
    }
    addfs(t, f, n);
    return 1;
}

static void sincosine(float deg, float *s, float *c) {
#ifdef HOST
    float sinf(float), cosf(float);
    *s = sinf(deg * 3.14159265f / 180), *c = cosf(deg * 3.14159265f / 180);
#else
    float a, b, r = 180;
    __asm { fldpi
            fmul deg
            fdiv r
            fsincos
            fstp b
            fstp a }
    *s = a, *c = b;
#endif
}

static void block(Text *t, const char *kind, int no) {
    adds(t, "\n# ------------------------------------------------ Variant\nDYNAMIC OBJECT START\nclass type: \"class ");
    adds(t, kind), adds(t, "\"\n["), adds(t, kind), adds(t, "] \"Variant_"), addi(t, (u32)no, 1), adds(t, "\"\n{\n");
}

/* a point that the computer karts drive round; f is a place of the changed track */
static void avoid(Text *t, int no, const float *f, float radius) {
    float one = 1;
    block(t, "Obstacle", no);
    adds(t, "    \"position\""), addfs(t, f, 3);
    adds(t, "\n    \"radius\""), addfs(t, &radius, 1), adds(t, "\n    \"height\""), addfs(t, &one, 1);
    adds(t, "\n    \"repulsion factor\""), addfs(t, &one, 1), adds(t, "\n}\n");
}

/* Posts that only stand in the way of karts from the other side, a little behind them as seen from the road. Track, then x y z radius in 1/10. */
static void other_way_posts(const Shape *s, Text *t) {
    static const short posts[][5] = {
        {2, 1503, 56, 1648, 60},
        {2, 1420, 56, 1571, 60},
    };
    int i, k;
    for (i = 0; i < (int)(sizeof posts / sizeof *posts); i++) {
        float f[3];
        if (posts[i][0] != s->level) continue;
        for (k = 0; k < 3; k++) f[k] = (float)posts[i][k + 1] / 10;
        point(s, f);
        avoid(t, 900 + i, f, (float)posts[i][4] / 10);
    }
}

/* objects of the variant behind those of the track: those of the other way round, then those of the track file */
static void added(const Shape *s, Text *t) {
    const char *p = s->text, *l, *q;
    int no = 1000;
    if (s->reverse) other_way_posts(s, t);
    if (!p) return;
    for (; p < s->end; p = l + 1) {
        Word c;
        float f[3], r[4], kind = 0;
        int box_, body, obstacle;
        l = eol(p, s->end);
        q = p;
        c = word(&q, l);
        box_ = is(c, "box"), body = is(c, "body"), obstacle = is(c, "obstacle");
        if (!box_ && !body && !obstacle) continue;
        if (body) kind = within(next_number(&q, l), 0, 4);
        f[0] = next_number(&q, l), f[1] = next_number(&q, l), f[2] = next_number(&q, l);
        r[1] = r[3] = 0;
        sincosine(next_number(&q, l) / 2, &r[2], &r[0]);
        if (obstacle) point(s, f); else stand(s, f);
        if (s->mirror) r[2] = -r[2];
        no++;
        if (obstacle) {
            q = p;
            word(&q, l), word(&q, l), word(&q, l), word(&q, l);
            avoid(t, no, f, within(next_number(&q, l), 1, 50));
            continue;
        }
        block(t, box_ ? "PowerUpElement" : "RigidBodyElement", no);
        adds(t, "    [GameElement] \"Variant_"), addi(t, (u32)no, 1);
        adds(t, "\"\n    {\n        \"Enabled\" 1\n        \"Visible\" 1\n        \"group\" 0\n        \"displayDistance\" 0\n    }\n\n    ");
        if (body) adds(t, "\"type\" "), addi(t, (u32)whole(kind), 1), adds(t, "\n    ");
        adds(t, body ? "\"position\"" : "\"Start Position\""), addfs(t, f, 3);
        adds(t, body ? "\n    \"rotation\"" : "\n    \"Start Rotation\""), addfs(t, r, 4);
        adds(t, "\n}\n");
    }
}

/* "start spline offset" of the track driven the other way, in 1/10000: as far before the line as on the original, at least 8 units (track_tool.py starts) */
static float other_way(int level) {
    const char *t = "0136" "9907" "0912" "9807" "0055" "9311" "0387" "9923";
    int i, v = 0;
    for (i = 0, t += 4 * (level - 1); i < 4; i++) v = v * 10 + t[i] - '0';
    return (float)v / 10000;
}

/* objects.txt, display.txt or misc.txt of the track. -> the new length */
static int settings(const Shape *s, const char *in, int size, char *out, int room, int objects) {
    Text t;
    const char *p = in, *e = in + size, *l, *q;
    Word name, top, none, key;
    int skip = 0;
    float before = 1;
    none.p = in, none.n = 0;
    name = top = none;
    t.p = out, t.end = out + room;
    for (; p < e; p = l + 1) {
        int indent = 0;
        l = eol(p, e);
        q = p;
        while (q < l && *q == ' ') q++, indent++;
        if (!indent && (starts(p, "DYNAMIC OBJECT START") || starts(p, "OBJECT START"))) {
            /* the object's name stands two lines on */
            const char *a = eol(p, e) + 1, *rest;
            a = a < e ? eol(a, e) + 1 : e;
            if (a < e) {
                word(&a, e);
                name = top = word(&a, eol(a, e));
                skip = command(s, 0, "remove", top, &rest) != 0;
            }
        }
        if (skip) {
            if (*p == '}' ) skip = 0;
            continue;
        }
        if (q < l && *q == '[') {
            const char *a = q;
            while (a < l && *a != ']') a++;
            if (a < l) a++, name = word(&a, l);
        } else if (q < l && *q == '"') {
            const char *a = q, *v, *ve = l, *set;
            char both[256];
            key = word(&a, l);
            v = a;
            set = setting(s, name, key, &ve);
            if (!set) set = setting(s, top, key, &ve);
            if (set) {
                const char *o = l;
                while (o > v && o[-1] == '\r') o--;
                ve = both + merged(both, sizeof both, v, o, set, ve), v = both;
            } else {
                ve = l;
            }
            while (ve > v && ve[-1] == '\r') ve--;
            add(&t, p, (int)(a - p));
            if (objects && s->reverse && !set && is(key, "start spline offset")) {
                float f = other_way(s->level);
                addfs(&t, &f, 1);
            } else if (objects && s->reverse && key.n >= 8 && (starts(key.p, "start    ") || starts(key.p, "end    "))) {
                /* a part of the road without respawns, seen from the other end: both borders of this pair change places */
                float f = 1 - next_number(&v, ve);
                if (starts(key.p, "start")) {
                    const char *o = l + 1, *oe = eol(l < e ? l + 1 : e, e);
                    before = f;
                    word(&o, oe);
                    f = 1 - next_number(&o, oe);
                } else {
                    f = before;
                }
                addfs(&t, &f, 1);
            } else if (!placed(s, &t, top, key, indent, v, ve)) {
                add(&t, v, (int)(ve - v));
            }
            adds(&t, "\r\n");
            continue;
        }
        add(&t, p, (int)(l - p) + (l < e));
    }
    if (objects) added(s, &t);
    return (int)(t.p - out);
}

/* ---------- which variant a track has ---------- */

#define BUILT_IN 8

static void builtin(Shape *s, u32 v) {
    static const u8 height[] = {2, 2, 2, 2, 1, 3, 4, 6};              /* in 50 %: 1, 2 reversed, mirrored, 3 both, 4..7 the height */
    s->reverse = v == 1 || v == 3;
    s->mirror = v == 2 || v == 3;
    s->k = v <= BUILT_IN - 1 ? (float)height[v] / 2 : 1;
    if (s->reverse) other_way_ramps(s);
}

/* the number in "...level0N...", or 0 */
static int level_in(const char *name) {
    for (; *name; name++) if (starts(name, "level0") && name[6] >= '1' && name[6] <= '8') return name[6] - '0';
    return 0;
}

static u32 hash(const char *name) {
    u32 h = 0x811C9DC5;
    for (; *name; name++) h = (h ^ (u32)(u8)lower(*name)) * 0x01000193;
    return h | 0x80000000;
}

/* the track that a track file is for, or 0 if it is none */
static int file_level(const char *p, const char *e) {
    const char *l, *q = p;
    l = eol(p, e);
    if (!is(word(&q, l), "mhk2") || !is(word(&q, l), "track") || nearest(next_number(&q, l)) != 1) return 0;
    for (p = l + 1; p < e; p = l + 1) {
        l = eol(p, e), q = p;
        if (is(word(&q, l), "track")) { int n = nearest(next_number(&q, l)); return n >= 1 && n <= 8 ? n : 0; }
    }
    return 0;
}

#ifndef HOST
#define WIN(address, result, args) (*(result (__stdcall **) args)address)
#define CreateFile WIN(0x595290, int, (const char *, u32, u32, void *, u32, u32, int))
#define ReadFile WIN(0x59528C, int, (int, void *, u32, u32 *, void *))
#define CloseHandle WIN(0x5952e4, int, (int))
#define FindFirst WIN(0x5952B8, int, (const char *, void *))
#define FindNext WIN(0x5952BC, int, (int, void *))
#define FindClose WIN(0x5952C0, int, (int))
#define MEMORY_FILE ((void *)0x59AA60)
#define ARCHIVE_FILE ((void *)0x59AACC)

typedef struct { u32 attributes; u32 rest[10]; char name[260]; char alt[16]; } Found;
typedef struct { void **vt; u8 *data; int size, pos; u8 eof; u8 pad[3]; } MemoryFile;

u32 __cdecl L_track_value(int level);                 /* the setting of the row, 0 where variants do not count */
int __cdecl L_track_level(void);                      /* the level of the race */

/* a file of data\tracks. -> its length */
static u32 read_track(const char *name, char *to, u32 room) {
    char path[300];
    Text t;
    int f;
    u32 n = 0;
    t.p = path, t.end = path + sizeof path - 1;
    adds(&t, "data\\tracks\\"), adds(&t, name);
    *t.p = 0;
    f = CreateFile(path, 0x80000000, 1, 0, 3, 0, 0);
    if (f == -1) return 0;
    if (!ReadFile(f, to, room, &n, 0)) n = 0;
    CloseHandle(f);
    return n;
}

/* looks through data\tracks for a file of this level: the one with this value (want != 0), or the one behind it in the list (next),
   the first one (next, after = 0). Its name goes to name. -> its value or 0. last: the last one */
static u32 look(int level, u32 want, int next, int last, char *name) {
    Found d;
    char head[2048];
    u32 v = 0, got = 0;
    int f = FindFirst("data\\tracks\\*.txt", &d), seen = !want;
    if (f == -1) return 0;
    do {
        u32 h = hash(d.name), n;
        if (!(d.attributes & 0x10)) {
            n = read_track(d.name, head, sizeof head);
            if (file_level(head, head + n) == level) {
                v = 0;
                if (last) v = h;
                else if (next ? seen : h == want) v = h;
                if (v) { got = v; if (name) copy(name, d.name, 260); if (!last) break; }
                if (h == want) seen = 1;
            }
        }
    } while (FindNext(f, &d));
    FindClose(f);
    return got;
}

/* the value left or right of this one in the row of a track */
u32 __cdecl track_step(int level, u32 v, int dir) {
    u32 n, p = 0;
    if (dir > 0) {
        if (v < BUILT_IN - 1) return v + 1;
        n = look(level, v < BUILT_IN ? 0 : v, 1, 0, 0);
        return n;
    }
    if (!v) { n = look(level, 0, 0, 1, 0); return n ? n : BUILT_IN - 1; }
    if (v < BUILT_IN) return v - 1;
    for (n = look(level, 0, 1, 0, 0); n && n != v; n = look(level, n, 1, 0, 0)) p = n;
    return p ? p : BUILT_IN - 1;
}

/* the shape of a track's variant; its text in a block of its own. -> 0: the original */
static int shape_of(Shape *s, int level) {
    u32 v = L_track_value(level), n;
    char name[260];
    clear(s, sizeof *s);
    s->level = level;
    s->k = 1;
    if (!v) return 0;
    if (v < BUILT_IN) { builtin(s, v); return 1; }
    if (!look(level, v, 0, 0, name)) return 0;
    s->text = ALLOC(MAX_TEXT);
    n = read_track(name, (char *)s->text, MAX_TEXT);
    s->end = s->text + n;
    parse(s);
    return 1;
}

static void shape_done(Shape *s) { if (s->text) FREE((void *)s->text); }

/* the name that the menu shows for a track file: its line "name", else the file's name. -> 0: there is no such file */
int __cdecl track_title(int level, u32 v, char *to, int room) {
    char name[260], text[2048];
    const char *p, *l, *q, *e;
    Text t;
    if (v < BUILT_IN || !look(level, v, 0, 0, name)) return 0;
    e = text + read_track(name, text, sizeof text);
    t.p = to, t.end = to + room - 1;
    for (p = text; p < e; p = l + 1) {
        l = eol(p, e), q = p;
        if (is(word(&q, l), "name")) {
            while (q < l && *q == ' ') q++;
            while (l > q && (l[-1] == '\r' || l[-1] == ' ')) l--;
            for (; q < l; q++) {
                /* the file is UTF-8, the game's texts are Windows-1252: the letters of both */
                char c = *q;
                if (((u8)c == 0xC2 || (u8)c == 0xC3) && q + 1 < l && ((u8)q[1] & 0xC0) == 0x80) {
                    q++;
                    c = (char)((u8)*q + ((u8)c == 0xC3 ? 0x40 : 0));
                }
                if (c != '<' && c != '>' && c != '%' && (u8)c >= 32) add(&t, &c, 1);
            }
            break;
        }
    }
    if (t.p == to) add(&t, name, length(name) - 4);
    *t.p = 0;
    return 1;
}

/* what the race asks for: bit 0 reversed, bit 1 mirrored, bit 2 any variant; the gravity in percent << 8 */
u32 __cdecl track_flags(int level) {
    Shape s;
    u32 r = 0;
    if (shape_of(&s, level)) r = 4 | (s.reverse ? 1 : 0) | (s.mirror ? 2 : 0) | ((u32)s.gravity << 8);
    shape_done(&s);
    return r;
}

/* FileManager::Open has opened this file: give it back changed */
MemoryFile *__cdecl track_open(const char *name, MemoryFile *file) {
    Shape s;
    const char *ext = name, *base = name, *p;
    int level, n, size, kind = 0, text = 0;
    u8 *in, *out;
    if (!file || (file->vt != MEMORY_FILE && file->vt != ARCHIVE_FILE)) return file;
    for (p = name; *p; p++) { if (*p == '.') ext = p; if (*p == '\\' || *p == '/') base = p + 1; }
    if (starts(ext, ".txt")) text = starts(base, "objects.txt") ? 2 : starts(base, "display.txt") || starts(base, "misc.txt");
    else if (!starts(ext, ".bsp") && !starts(ext, ".dff") && !starts(ext, ".spl") && !starts(ext, ".anm")) return file;
    else if (starts(base, "skydome") || starts(base, "star_pos")) kind = F_SKY;
    else if (starts(base, "camera")) kind = F_CAMERA;
    else if (starts(base, "collision_drop") || starts(base, "collision_border")) kind = F_DROP;
    if (starts(ext, ".txt") && !text) return file;
    level = level_in(name);
    if (!level) {
        if (!starts(name, "<LP>")) return file;
        level = L_track_level();
    }
    if (level < 1 || level > 8 || !shape_of(&s, level)) { return file; }
    size = ((int (__fastcall *)(void *, int))file->vt[9])(file, 0);
    in = ALLOC(size + 1);
    ((int (__fastcall *)(void *, int, void *, int))file->vt[4])(file, 0, in, size);
    in[size] = 0;
    if (text) {
        n = (s.end - s.text) * 16 + 2 * size + 65536;
        out = ALLOC(n);
        n = settings(&s, (const char *)in, size, (char *)out, n, text == 2);
    } else {
        out = ALLOC(size + size / 8 + 65536);
        n = (int)model(&s, in, size, out, kind);
    }
    FREE(in);
    shape_done(&s);
    ((void (__fastcall *)(void *, int, int))file->vt[0])(file, 0, 1);          /* the file as it was: closed and gone */
    file = ALLOC(sizeof *file);
    file->vt = MEMORY_FILE;
    file->data = out, file->size = n, file->pos = 0, file->eof = 0;
    return file;
}
#endif
