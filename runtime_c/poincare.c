#include <stddef.h>
#include <math.h>
#include <stdint.h>

static inline float dot_f32(const float* a, const float* b, int dim) {
    float s = 0.0f;
    for (int i = 0; i < dim; i++) s += a[i] * b[i];
    return s;
}

static inline void project_ball(float* x, int dim, float max_norm) {
    float n2 = dot_f32(x, x, dim);
    if (n2 >= max_norm * max_norm) {
        float scale = max_norm / sqrtf(n2 + 1e-12f);
        for (int i = 0; i < dim; i++) x[i] *= scale;
    }
}

/* Гиперболическое расстояние d_B(u, v) в шаре Пуанкаре */
float poincare_dist(const float* u, const float* v, int dim) {
    float u2 = dot_f32(u, u, dim);
    float v2 = dot_f32(v, v, dim);
    float diff2 = 0.0f;
    for (int i = 0; i < dim; i++) {
        float d = u[i] - v[i];
        diff2 += d * d;
    }
    float denom = (1.0f - u2) * (1.0f - v2);
    if (denom < 1e-7f) denom = 1e-7f;
    float arg = 1.0f + 2.0f * diff2 / denom;
    if (arg < 1.0f) arg = 1.0f;
    return acoshf(arg);
}

/* Поиск top-K ближайших узлов по геодезической во всём шаре за один проход */
void poincare_knn(
    const float* embeddings, int n_nodes, int dim,
    const float* query, int k,
    int32_t* out_ids, float* out_dists
) {
    for (int j = 0; j < k; j++) {
        out_ids[j] = -1;
        out_dists[j] = 1e30f;
    }
    for (int i = 0; i < n_nodes; i++) {
        float d = poincare_dist(embeddings + (size_t)i * dim, query, dim);
        if (d < out_dists[k - 1]) {
            int pos = k - 1;
            while (pos > 0 && d < out_dists[pos - 1]) {
                out_dists[pos] = out_dists[pos - 1];
                out_ids[pos] = out_ids[pos - 1];
                pos--;
            }
            out_dists[pos] = d;
            out_ids[pos] = i;
        }
    }
}

/* Один батч-шаг Риманова SGD (сближение связанных пар, отталкивание случайных) */
void poincare_train_step(
    float* embeddings, int n_nodes, int dim,
    const int32_t* src_ids, const int32_t* dst_ids, const int32_t* neg_ids,
    int n_edges, float lr
) {
    const float max_norm = 0.985f;
    for (int e = 0; e < n_edges; e++) {
        int u_idx = src_ids[e];
        int v_idx = dst_ids[e];
        int n_idx = neg_ids[e];
        if (u_idx < 0 || v_idx < 0 || n_idx < 0 || u_idx >= n_nodes || v_idx >= n_nodes || n_idx >= n_nodes) continue;

        float* u = embeddings + (size_t)u_idx * dim;
        float* v = embeddings + (size_t)v_idx * dim;
        float* w = embeddings + (size_t)n_idx * dim;

        float u2 = dot_f32(u, u, dim);
        float v2 = dot_f32(v, v, dim);
        float w2 = dot_f32(w, w, dim);

        float scale_u = 0.25f * (1.0f - u2) * (1.0f - u2);
        float scale_v = 0.25f * (1.0f - v2) * (1.0f - v2);
        float scale_w = 0.25f * (1.0f - w2) * (1.0f - w2);

        /* Притяжение (u <-> v) и мягкое отталкивание (u <-> w) по гиперболическому градиенту */
        float d_pos = poincare_dist(u, v, dim) + 1e-4f;
        float d_neg = poincare_dist(u, w, dim) + 1e-4f;
        float rep_factor = (d_neg < 2.2f) ? (0.6f / d_neg) : 0.0f;

        for (int i = 0; i < dim; i++) {
            float pull = (v[i] - u[i]) / d_pos;
            float push = (u[i] - w[i]) * rep_factor;
            u[i] += lr * scale_u * (pull + push);
            v[i] += lr * scale_v * (-pull);
            w[i] -= lr * scale_w * push;
        }
        project_ball(u, dim, max_norm);
        project_ball(v, dim, max_norm);
        project_ball(w, dim, max_norm);
    }
}

/* HyCon + HEST проектор: переносит точку z* из шара Пуанкаре B^16
   в ортогональное подпространство Qwen (dim_qwen=1536) через касательную карту log_0 */
void poincare_hycon_project(
    const float* z_star, int dim_ball,
    const float* ortho_basis, int dim_qwen,
    float entropy_gate, float* out_delta
) {
    float r2 = dot_f32(z_star, z_star, dim_ball);
    float r = sqrtf(r2 + 1e-12f);
    if (r > 0.985f) r = 0.985f;

    /* Логарифмическая карта log_0(z*) = atanh(r) * (z* / r) */
    float log_scale = (r > 1e-6f) ? (atanhf(r) / r) : 1.0f;
    /* Конформный множитель параллельного переноса HyCon: (1 - ||z*||^2) */
    float conformal = (1.0f - r2);
    if (conformal < 0.05f) conformal = 0.05f;

    float total_gain = log_scale * conformal * entropy_gate;

    float tang[64];
    int d_b = (dim_ball < 64) ? dim_ball : 64;
    for (int j = 0; j < d_b; j++) {
        tang[j] = z_star[j] * total_gain;
    }

    /* Ортогональный подъём Q * tang (сохраняет норму и не ломает чужие направления Qwen) */
    for (int i = 0; i < dim_qwen; i++) {
        const float* row = ortho_basis + (size_t)i * dim_ball;
        float acc = 0.0f;
        for (int j = 0; j < d_b; j++) {
            acc += row[j] * tang[j];
        }
        out_delta[i] = acc;
    }
}
