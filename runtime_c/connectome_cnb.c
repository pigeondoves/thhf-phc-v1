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
    char magic[4];           /* "CNB2" */
    uint32_t version;
    uint32_t n_nodes;
    uint32_t n_edges;
    uint32_t n_clusters;
    uint32_t dim_ball;
    float small_world_p;
    float ei_balance;
    float recurrence_depth;
    float spike_temp;
    float sparsity;
    float bilateral_lr;
    float deep_yin_gate;
    char reserved[8];
} CnbHeaderV2;

typedef struct {
    int fd;
    size_t file_size;
    uint8_t* map_ptr;
    CnbHeaderV2 hdr;
    const float* emb;
    const int32_t* cluster_id;
    const int8_t* side_lr;
    const int32_t* row_ptr;
    const int32_t* col_idx;
    const float* weights;
} CnbContextV2;

CnbContextV2* cnb_open(const char* path) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) return NULL;
    struct stat st;
    if (fstat(fd, &st) < 0) { close(fd); return NULL; }
    uint8_t* ptr = (uint8_t*)mmap(NULL, st.st_size, PROT_READ, MAP_SHARED, fd, 0);
    if (ptr == MAP_FAILED) { close(fd); return NULL; }

    CnbContextV2* ctx = (CnbContextV2*)calloc(1, sizeof(CnbContextV2));
    ctx->fd = fd;
    ctx->file_size = st.st_size;
    ctx->map_ptr = ptr;
    memcpy(&ctx->hdr, ptr, sizeof(CnbHeaderV2));
    if (memcmp(ctx->hdr.magic, "CNB2", 4) != 0) {
        munmap(ptr, st.st_size); close(fd); free(ctx); return NULL;
    }

    size_t off = sizeof(CnbHeaderV2);
    size_t N = ctx->hdr.n_nodes;
    size_t E = ctx->hdr.n_edges;
    size_t D = ctx->hdr.dim_ball;

    ctx->emb        = (const float*)(ptr + off);   off += N * D * sizeof(float);
    ctx->cluster_id = (const int32_t*)(ptr + off); off += N * sizeof(int32_t);
    ctx->side_lr    = (const int8_t*)(ptr + off);  off += N * sizeof(int8_t);
    ctx->row_ptr    = (const int32_t*)(ptr + off); off += (N + 1) * sizeof(int32_t);
    ctx->col_idx    = (const int32_t*)(ptr + off); off += E * sizeof(int32_t);
    ctx->weights    = (const float*)(ptr + off);
    return ctx;
}

void cnb_close(CnbContextV2* ctx) {
    if (!ctx) return;
    if (ctx->map_ptr) munmap(ctx->map_ptr, ctx->file_size);
    if (ctx->fd >= 0) close(ctx->fd);
    free(ctx);
}

static uint32_t cnb2_rng = 918273645u;
static inline float cnb2_rand(void) {
    cnb2_rng = cnb2_rng * 1664525u + 1013904223u;
    return (float)(cnb2_rng >> 8) / 16777216.0f;
}

int cnb_avalanche_walk(
    const CnbContextV2* ctx,
    const int32_t* seed_ids, int n_seeds,
    int target_side, int deep_yin_mode,
    int max_steps, uint32_t user_seed,
    int32_t* out_ids, int32_t* out_clusters
) {
    if (!ctx || n_seeds <= 0) return 0;
    cnb2_rng ^= user_seed;

    int N = (int)ctx->hdr.n_nodes;
    float rec = ctx->hdr.recurrence_depth;
    float temp = ctx->hdr.spike_temp;
    float lat_w = ctx->hdr.bilateral_lr;
    float yin_g = ctx->hdr.deep_yin_gate;

    float* pot = (float*)calloc(N, sizeof(float));
    float* refr = (float*)calloc(N, sizeof(float));

    for (int i = 0; i < n_seeds; i++) {
        int s = seed_ids[i];
        if (s >= 0 && s < N) pot[s] += 1.6f;
    }

    int count = 0;
    for (int step = 0; step < max_steps; step++) {
        int best_u = -1;
        float best_v = -1e9f;
        for (int u = 0; u < N; u++) {
            float effective = pot[u] - refr[u];
            if (effective > 0.08f) {
                float lat_bonus = (target_side != 0 && ctx->side_lr[u] == -target_side) ? (0.35f * lat_w) : 0.0f;
                float noisy = effective + lat_bonus + (cnb2_rand() - 0.5f) * temp * 0.45f;
                if (noisy > best_v) {
                    best_v = noisy;
                    best_u = u;
                }
            }
        }
        if (best_u < 0) break;

        out_ids[count] = best_u;
        out_clusters[count] = ctx->cluster_id[best_u];
        count++;

        float fired_energy = pot[best_u];
        if (deep_yin_mode) fired_energy *= (1.0f + 0.5f * yin_g);
        pot[best_u] = 0.0f;
        refr[best_u] += 2.3f;

        int start = ctx->row_ptr[best_u];
        int end   = ctx->row_ptr[best_u + 1];
        for (int e = start; e < end; e++) {
            int v = ctx->col_idx[e];
            float w = ctx->weights[e];
            if (ctx->side_lr[best_u] != 0 && ctx->side_lr[v] == -ctx->side_lr[best_u]) {
                w *= (1.0f + lat_w);
            }
            pot[v] += fired_energy * w;
        }

        for (int u = 0; u < N; u++) {
            pot[u] *= rec;
            refr[u] *= 0.65f;
        }
    }

    free(pot);
    free(refr);
    return count;
}
