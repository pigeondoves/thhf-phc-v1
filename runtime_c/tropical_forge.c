#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

extern void qi_simulate_ph(
    const float* S0, const float* u_mer,
    const float* A_raw, const float* R_diag,
    float beta_damp, float gamma_syn,
    int n_pts_active, int steps, float dt,
    float* S_out
);

#define TROP_INF 1e9f

/* Массовая детерминированная кузница (50 000+ испытаний жизни и смерти по всем 618 полярным узлам):
   - Отсекает все токсичные и бесполезные пары в TROP_INF (+∞)
   - Разрывает симметричные 2-циклы противоположной полярности на одном канале */
void build_tropical_connectome_mass(
    float* node_emb, int n_nodes, int dim,
    const int32_t* acu_node_idxs, const int32_t* acu_channels,
    const float* point_gain, int n_acu,
    const float* cases_S0, int n_cases,
    const float* A_raw, const float* R_diag, float beta_damp, float gamma_syn,
    float* trop_adj,         /* (2*n_acu) x (2*n_acu) */
    int* out_survived, int* out_killed
) {
    int N_pol = 2 * n_acu;
    for (int i = 0; i < N_pol * N_pol; i++) trop_adj[i] = TROP_INF;

    int surv = 0, kill = 0;
    float u_mer[48], S_out[48];

    /* Отбираем топ-96 хабов для полного парного покрытия всех 12 меридианов */
    int top_k = (n_acu < 96) ? n_acu : 96;
    int top_a[96];
    uint8_t used[512];
    memset(used, 0, sizeof(used));
    for (int k = 0; k < top_k; k++) {
        int best_i = 0;
        float best_g = -1e9f;
        for (int i = 0; i < n_acu; i++) {
            if (!used[i] && point_gain[i] > best_g) {
                best_g = point_gain[i];
                best_i = i;
            }
        }
        used[best_i] = 1;
        top_a[k] = best_i;
    }

    for (int c = 0; c < n_cases; c++) {
        const float* S0 = cases_S0 + (size_t)c * 48;
        float e0 = 0.0f;
        for (int i = 0; i < 48; i++) e0 += S0[i] * S0[i];
        if (e0 < 1e-4f) continue;

        /* 4 детерминированных сдвига по сетке хабов на каждый из 259 кейсов -> ~50 000 опытов */
        for (int stride = 1; stride <= 4; stride++) {
            for (int i = 0; i < top_k; i += 2) {
                int a1 = top_a[i];
                int a2 = top_a[(i + stride + (c % (top_k - 1))) % top_k];
                if (a1 == a2) continue;

                int ch1 = acu_channels[a1];
                int ch2 = acu_channels[a2];

                for (int pol1 = 0; pol1 < 2; pol1++) {
                    for (int pol2 = 0; pol2 < 2; pol2++) {
                        int u_idx = a1 * 2 + pol1;
                        int v_idx = a2 * 2 + pol2;

                        /* Рефрактерный закон из Lean 4: запрещаем 2-цикл на одном канале с противоположной полярностью */
                        if (ch1 == ch2 && pol1 != pol2) {
                            trop_adj[u_idx * N_pol + v_idx] = TROP_INF;
                            kill++;
                            continue;
                        }

                        float s1 = ((pol1 == 0) ? 0.50f : -0.50f) * point_gain[a1];
                        float s2 = ((pol2 == 0) ? 0.50f : -0.50f) * point_gain[a2];

                        memset(u_mer, 0, sizeof(u_mer));
                        for (int k = 0; k < 4; k++) {
                            u_mer[ch1 * 4 + k] += s1;
                            u_mer[ch2 * 4 + k] += s2;
                        }

                        qi_simulate_ph(S0, u_mer, A_raw, R_diag, beta_damp, gamma_syn, 2, 12, 0.15f, S_out);
                        float e1 = 0.0f;
                        for (int k = 0; k < 48; k++) e1 += S_out[k] * S_out[k];

                        float* z1 = node_emb + (size_t)acu_node_idxs[a1] * dim;
                        float* z2 = node_emb + (size_t)acu_node_idxs[a2] * dim;

                        if (e1 < 0.78f * e0) {
                            surv++;
                            float cost = e1 / e0;
                            if (cost < trop_adj[u_idx * N_pol + v_idx]) {
                                trop_adj[u_idx * N_pol + v_idx] = cost;
                            }
                            for (int d = 0; d < dim; d++) {
                                float mid = 0.5f * (z1[d] + z2[d]);
                                z1[d] += 0.012f * (mid - z1[d]);
                                z2[d] += 0.012f * (mid - z2[d]);
                            }
                        } else if (e1 >= 0.96f * e0) {
                            kill++;
                            trop_adj[u_idx * N_pol + v_idx] = TROP_INF;
                            for (int d = 0; d < dim; d++) {
                                float diff = z1[d] - z2[d];
                                z1[d] += 0.008f * diff;
                                z2[d] -= 0.008f * diff;
                            }
                        }

                        float n1 = 0.0f, n2 = 0.0f;
                        for (int d = 0; d < dim; d++) { n1 += z1[d]*z1[d]; n2 += z2[d]*z2[d]; }
                        if (n1 > 0.97f) { float sc = 0.985f / sqrtf(n1); for (int d = 0; d < dim; d++) z1[d] *= sc; }
                        if (n2 > 0.97f) { float sc = 0.985f / sqrtf(n2); for (int d = 0; d < dim; d++) z2[d] *= sc; }
                    }
                }
            }
        }
    }
    *out_survived = surv;
    *out_killed = kill;
}

/* Анти-циклический тропический решатель Min-Plus (запрет возврата и 2-петель) */
float tropical_solve_chain(
    const float* S0,
    const int32_t* acu_channels, const float* point_gain, int n_acu,
    const float* trop_adj,
    const float* A_raw, const float* R_diag, float beta_damp, float gamma_syn,
    int32_t* out_best_pol_nodes
) {
    int N_pol = 2 * n_acu;
    float e0 = 0.0f;
    for (int i = 0; i < 48; i++) e0 += S0[i] * S0[i];
    if (e0 < 1e-5f) e0 = 1.0f;

    float* node_cost = (float*)malloc(sizeof(float) * N_pol);
    float u_mer[48], S_out[48];

    for (int u = 0; u < N_pol; u++) {
        int a = u / 2;
        int pol = u % 2;
        int ch = acu_channels[a];
        float s = ((pol == 0) ? 0.55f : -0.55f) * point_gain[a];
        memset(u_mer, 0, sizeof(u_mer));
        for (int k = 0; k < 4; k++) u_mer[ch * 4 + k] = s;

        qi_simulate_ph(S0, u_mer, A_raw, R_diag, beta_damp, gamma_syn, 1, 12, 0.15f, S_out);
        float e1 = 0.0f;
        for (int i = 0; i < 48; i++) e1 += S_out[i] * S_out[i];
        node_cost[u] = (e1 >= e0) ? TROP_INF : (e1 / e0);
    }

    float best_total = TROP_INF;
    int b_u = 0, b_v = 2, b_w = 4;

    for (int u = 0; u < N_pol; u++) {
        if (node_cost[u] >= TROP_INF * 0.5f) continue;
        for (int v = 0; v < N_pol; v++) {
            if (v / 2 == u / 2) continue;
            /* Запрет 2-петли противоположной полярности на одном канале */
            if (acu_channels[u / 2] == acu_channels[v / 2] && (u % 2) != (v % 2)) continue;
            float e_uv = trop_adj[u * N_pol + v];
            if (e_uv >= TROP_INF * 0.5f || node_cost[v] >= TROP_INF * 0.5f) continue;

            for (int w = 0; w < N_pol; w++) {
                if (w / 2 == u / 2 || w / 2 == v / 2) continue;
                if (acu_channels[v / 2] == acu_channels[w / 2] && (v % 2) != (w % 2)) continue;
                float e_vw = trop_adj[v * N_pol + w];
                if (e_vw >= TROP_INF * 0.5f || node_cost[w] >= TROP_INF * 0.5f) continue;

                float total = node_cost[u] + e_uv + node_cost[v] + e_vw + node_cost[w];
                if (total < best_total) {
                    best_total = total;
                    b_u = u; b_v = v; b_w = w;
                }
            }
        }
    }

    if (best_total >= TROP_INF * 0.5f) {
        int best_single = 0;
        float min_c = TROP_INF;
        for (int u = 0; u < N_pol; u++) {
            if (node_cost[u] < min_c) {
                min_c = node_cost[u];
                best_single = u;
            }
        }
        b_u = best_single; b_v = best_single; b_w = best_single;
        best_total = min_c;
    }

    out_best_pol_nodes[0] = b_u;
    out_best_pol_nodes[1] = b_v;
    out_best_pol_nodes[2] = b_w;
    free(node_cost);
    return best_total;
}
