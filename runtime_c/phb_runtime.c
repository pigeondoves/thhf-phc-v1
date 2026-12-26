#include <math.h>
#include <fcntl.h>
#include <stdio.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>

typedef struct {
    char magic[4];
    uint32_t version;
    uint32_t vocab_size;
    uint32_t dim_ball;
    uint32_t dim_qwen;
    char reserved[44];
} PhbHeader;

typedef struct {
    int fd;
    size_t file_size;
    uint8_t* map_ptr;
    PhbHeader hdr;
    const uint16_t* ball_f16; /* vocab_size * dim_ball */
    const float* v16;         /* dim_qwen * dim_ball */
    const float* J;           /* dim_ball * dim_ball */
    const float* R;           /* dim_ball */
} PhbContext;

/* Быстрая конвертация IEEE-754 half (uint16_t) -> float32 */
static inline float fp16_to_fp32(uint16_t h) {
    uint32_t s = (uint32_t)(h & 0x8000u) << 16;
    uint32_t e = (h >> 10) & 0x1Fu;
    uint32_t m = h & 0x03FFu;
    uint32_t out;
    if (e == 0) {
        if (m == 0) {
            out = s;
        } else {
            e = 1;
            while ((m & 0x0400u) == 0) { m <<= 1; e--; }
            m &= 0x03FFu;
            out = s | ((e + 112) << 23) | (m << 13);
        }
    } else if (e == 31) {
        out = s | 0x7F800000u | (m << 13);
    } else {
        out = s | ((e + 112) << 23) | (m << 13);
    }
    float f;
    memcpy(&f, &out, sizeof(f));
    return f;
}

PhbContext* phb_open(const char* path) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) return NULL;
    struct stat st;
    if (fstat(fd, &st) < 0) { close(fd); return NULL; }

    uint8_t* ptr = (uint8_t*)mmap(NULL, st.st_size, PROT_READ, MAP_SHARED, fd, 0);
    if (ptr == MAP_FAILED) { close(fd); return NULL; }

    PhbContext* ctx = (PhbContext*)calloc(1, sizeof(PhbContext));
    ctx->fd = fd;
    ctx->file_size = st.st_size;
    ctx->map_ptr = ptr;
    memcpy(&ctx->hdr, ptr, sizeof(PhbHeader));

    if (memcmp(ctx->hdr.magic, "PHB1", 4) != 0) {
        munmap(ptr, st.st_size);
        close(fd);
        free(ctx);
        return NULL;
    }

    size_t off = sizeof(PhbHeader);
    size_t n_ball = (size_t)ctx->hdr.vocab_size * ctx->hdr.dim_ball;
    size_t n_v16  = (size_t)ctx->hdr.dim_qwen * ctx->hdr.dim_ball;
    size_t n_j    = (size_t)ctx->hdr.dim_ball * ctx->hdr.dim_ball;

    ctx->ball_f16 = (const uint16_t*)(ptr + off); off += n_ball * sizeof(uint16_t);
    ctx->v16      = (const float*)(ptr + off);    off += n_v16 * sizeof(float);
    ctx->J        = (const float*)(ptr + off);    off += n_j * sizeof(float);
    ctx->R        = (const float*)(ptr + off);
    return ctx;
}

void phb_close(PhbContext* ctx) {
    if (!ctx) return;
    if (ctx->map_ptr) munmap(ctx->map_ptr, ctx->file_size);
    if (ctx->fd >= 0) close(ctx->fd);
    free(ctx);
}

/* DEQ-решатель неподвижной точки в касательном пространстве шара Пуанкаре:
   крутит мысль z до сходимости ||z_{k+1} - z_k|| < tol по Port-Hamiltonian потоку (J - R) */
int phb_solve_equilibrium(
    const PhbContext* ctx,
    const float* z_in,
    int max_iters,
    float tol,
    float* z_star_out
) {
    int d = (int)ctx->hdr.dim_ball;
    float z[64], z_next[64];
    if (d > 64) d = 64;

    /* Переводим вход из шара в касательное пространство log_0(z_in) */
    float n2 = 0.0f;
    for (int i = 0; i < d; i++) n2 += z_in[i] * z_in[i];
    float r = sqrtf(n2 + 1e-12f);
    if (r > 0.985f) r = 0.985f;
    float scale_in = (r > 1e-6f) ? (atanhf(r) / r) : 1.0f;
    for (int i = 0; i < d; i++) z[i] = z_in[i] * scale_in;

    float u_drive[64];
    memcpy(u_drive, z, d * sizeof(float));

    int it = 0;
    for (it = 1; it <= max_iters; it++) {
        float diff2 = 0.0f;
        for (int i = 0; i < d; i++) {
            float flow = 0.0f;
            for (int j = 0; j < d; j++) {
                flow += ctx->J[i * d + j] * z[j];
            }
            /* Шаг демпфированной неподвижной точки с подпиткой u_drive */
            float target = 0.65f * u_drive[i] + 0.35f * (z[i] + 0.25f * (flow - ctx->R[i] * z[i]));
            z_next[i] = 0.5f * z[i] + 0.5f * target;
            float df = z_next[i] - z[i];
            diff2 += df * df;
        }
        memcpy(z, z_next, d * sizeof(float));
        if (sqrtf(diff2) < tol) break;
    }

    /* Обратная экспоненциальная карта exp_0(z) -> обратно в открытый шар Пуанкаре B^16 */
    float tn2 = 0.0f;
    for (int i = 0; i < d; i++) tn2 += z[i] * z[i];
    float tr = sqrtf(tn2 + 1e-12f);
    float scale_out = (tr > 1e-6f) ? (tanhf(tr) / tr) : 1.0f;
    for (int i = 0; i < d; i++) z_star_out[i] = z[i] * scale_out;
    return it;
}

/* Поиск top-K ближайших токенов во всём 152K гиперболическом словаре за 1 проход */
void phb_decode_nearest(
    const PhbContext* ctx,
    const float* z_star,
    int k,
    int32_t* out_ids,
    float* out_dists
) {
    int V = (int)ctx->hdr.vocab_size;
    int d = (int)ctx->hdr.dim_ball;
    for (int j = 0; j < k; j++) {
        out_ids[j] = -1;
        out_dists[j] = 1e30f;
    }

    float z2 = 0.0f;
    for (int i = 0; i < d; i++) z2 += z_star[i] * z_star[i];
    if (z2 > 0.99f) z2 = 0.99f;

    for (int v = 0; v < V; v++) {
        const uint16_t* row = ctx->ball_f16 + (size_t)v * d;
        float e2 = 0.0f, diff2 = 0.0f;
        for (int i = 0; i < d; i++) {
            float ei = fp16_to_fp32(row[i]);
            e2 += ei * ei;
            float df = z_star[i] - ei;
            diff2 += df * df;
        }
        if (e2 > 0.99f) e2 = 0.99f;
        float denom = (1.0f - z2) * (1.0f - e2);
        if (denom < 1e-6f) denom = 1e-6f;
        float arg = 1.0f + 2.0f * diff2 / denom;
        if (arg < 1.0f) arg = 1.0f;
        float dist = acoshf(arg);

        if (dist < out_dists[k - 1]) {
            int pos = k - 1;
            while (pos > 0 && dist < out_dists[pos - 1]) {
                out_dists[pos] = out_dists[pos - 1];
                out_ids[pos] = out_ids[pos - 1];
                pos--;
            }
            out_dists[pos] = dist;
            out_ids[pos] = v;
        }
    }
}
