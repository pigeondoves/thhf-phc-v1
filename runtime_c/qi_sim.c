#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define N_MER 12
#define N_SUB 4

/* Физически точная Port-Hamiltonian динамика Ци:
   - Ци и Кровь (s=0,1) циркулируют по кососимметричному графу J = 0.5*(A - A^T) (закон сохранения)
   - Патологические Жар и Сырость (s=2,3) выводятся через матрицу диссипации R >= 0
   - Импульс игл пропорционален оставшемуся отклонению |val| (гомеостаз без перелёта через 0) */
void qi_simulate_ph(
    const float* S0,
    const float* u_mer,
    const float* A_raw,
    const float* R_diag,
    float beta_damp,
    float gamma_syn,
    int n_pts_active,
    int steps,
    float dt,
    float* S_out
) {
    float cur[N_MER * N_SUB];
    float nxt[N_MER * N_SUB];
    memcpy(cur, S0, sizeof(cur));

    float J[N_MER * N_MER];
    float R[N_MER];
    for (int i = 0; i < N_MER; i++) {
        R[i] = log1pf(expf(R_diag[i])) * 0.12f;
        for (int j = 0; j < N_MER; j++) {
            J[i * N_MER + j] = 0.25f * (A_raw[i * N_MER + j] - A_raw[j * N_MER + i]);
        }
    }

    float syn_boost = 1.0f + gamma_syn * (float)(n_pts_active > 1 ? (n_pts_active - 1) : 0) * 0.35f;
    if (syn_boost > 2.5f) syn_boost = 2.5f;

    for (int st = 0; st < steps; st++) {
        for (int m = 0; m < N_MER; m++) {
            /* Нелинейный шлюз CDE: сырость (sub=3) блокирует тонизацию Ци (sub=0) */
            float damp_m = fmaxf(0.0f, cur[m * N_SUB + 3]);
            float block_factor = 1.0f / (1.0f + beta_damp * damp_m * damp_m);

            for (int s = 0; s < N_SUB; s++) {
                float val = cur[m * N_SUB + s];
                float circ = 0.0f;
                if (s < 2) {
                    /* Циркуляция только для здоровых субстанций (Ци и Кровь) */
                    for (int src = 0; src < N_MER; src++) {
                        circ += J[m * N_MER + src] * cur[src * N_SUB + s];
                    }
                }
                float drain = -R[m] * val;
                float gain = (s == 0 && u_mer[m * N_SUB + 0] > 0.0f) ? block_factor : 1.0f;
                /* Гомеостатический регулятор: сила иглы затухает по мере приближения val к 0 */
                float homeo = fabsf(val) + 0.08f;
                float needle = u_mer[m * N_SUB + s] * homeo * syn_boost * gain;

                float updated = val + dt * (circ + drain + needle);
                /* Не допускаем инверсии знака патологии при дренаже */
                if (val > 0.0f && updated < 0.0f) updated = 0.0f;
                if (val < 0.0f && updated > 0.0f) updated = 0.0f;
                nxt[m * N_SUB + s] = updated;
            }
        }
        memcpy(cur, nxt, sizeof(cur));
    }
    memcpy(S_out, cur, sizeof(cur));
}

static inline float pathology_energy(const float* S) {
    float e = 0.0f;
    for (int i = 0; i < N_MER * N_SUB; i++) e += S[i] * S[i];
    return e;
}

float qi_calibrate_ph(
    float* params,
    const float* theta_anchor,
    const float* fisher_diag,
    float ewc_lambda,
    const float* cases_S0,
    const float* cases_u_pos,
    const float* cases_u_neg,
    const int32_t* cases_npts,
    int n_cases,
    int iters,
    float lr
) {
    const int P = 158;
    float delta[158], p_plus[158], p_minus[158];
    float S_tmp[N_MER * N_SUB];
    uint32_t rng = 987654321u;
    float last_loss = 0.0f;

    for (int it = 0; it < iters; it++) {
        float c_k = 0.03f / powf((float)(it + 1), 0.14f);
        float a_k = lr / powf((float)(it + 1), 0.50f);

        for (int i = 0; i < P; i++) {
            rng = rng * 1664525u + 1013904223u;
            delta[i] = (rng & 0x80000000u) ? 1.0f : -1.0f;
            p_plus[i] = params[i] + c_k * delta[i];
            p_minus[i] = params[i] - c_k * delta[i];
        }

        float loss_p = 0.0f, loss_m = 0.0f;
        for (int c = 0; c < n_cases; c++) {
            const float* s0 = cases_S0 + (size_t)c * (N_MER * N_SUB);
            const float* up = cases_u_pos + (size_t)c * (N_MER * N_SUB);
            const float* un = cases_u_neg + (size_t)c * (N_MER * N_SUB);
            int np = cases_npts[c];

            qi_simulate_ph(s0, up, p_plus, p_plus + 144, fabsf(p_plus[156]), fabsf(p_plus[157]), np, 12, 0.15f, S_tmp);
            float ep_pos = pathology_energy(S_tmp);
            qi_simulate_ph(s0, un, p_plus, p_plus + 144, fabsf(p_plus[156]), fabsf(p_plus[157]), 1, 12, 0.15f, S_tmp);
            float ep_neg = pathology_energy(S_tmp);
            loss_p += ep_pos + fmaxf(0.0f, 0.50f - (ep_neg - ep_pos));

            qi_simulate_ph(s0, up, p_minus, p_minus + 144, fabsf(p_minus[156]), fabsf(p_minus[157]), np, 12, 0.15f, S_tmp);
            float em_pos = pathology_energy(S_tmp);
            qi_simulate_ph(s0, un, p_minus, p_minus + 144, fabsf(p_minus[156]), fabsf(p_minus[157]), 1, 12, 0.15f, S_tmp);
            float em_neg = pathology_energy(S_tmp);
            loss_m += em_pos + fmaxf(0.0f, 0.50f - (em_neg - em_pos));
        }

        if (ewc_lambda > 0.0f && theta_anchor != NULL && fisher_diag != NULL) {
            for (int i = 0; i < P; i++) {
                float dp = p_plus[i] - theta_anchor[i];
                float dm = p_minus[i] - theta_anchor[i];
                loss_p += ewc_lambda * fisher_diag[i] * dp * dp * (float)n_cases;
                loss_m += ewc_lambda * fisher_diag[i] * dm * dm * (float)n_cases;
            }
        }

        float grad = (loss_p - loss_m) / (2.0f * c_k * (float)n_cases);
        for (int i = 0; i < P; i++) {
            params[i] -= a_k * grad * delta[i];
            if (params[i] > 1.8f) params[i] = 1.8f;
            if (params[i] < -1.8f) params[i] = -1.8f;
        }
        last_loss = 0.5f * (loss_p + loss_m) / (float)n_cases;
    }
    return last_loss;
}
