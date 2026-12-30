#!/usr/bin/env python3
import os, re, math, struct, sqlite3
import numpy as np

MERIDIANS = ["LU", "LI", "ST", "SP", "HT", "SI", "BL", "KI", "PC", "TE", "GB", "LR"]

def _embed_tangent(text: str, ball: np.ndarray, tok_map: dict) -> np.ndarray:
    toks = re.findall(r"[\u4e00-\u9fff]{1,2}", text) + [w.lower() for w in re.findall(r"[\u0400-\u04FFA-Za-z]{3,}", text)]
    vecs = [ball[tok_map[t]] for t in toks if t in tok_map]
    if not vecs:
        return np.zeros(ball.shape[1], dtype=np.float32)
    v = np.mean(vecs, axis=0)
    rn = min(0.985, max(1e-6, float(np.linalg.norm(v))))
    tang = (math.atanh(rn) / rn) * v
    n = float(np.linalg.norm(tang))
    return tang / n if n > 1e-6 else tang

class BayesianProbeEngine:
    """Апостериорный фильтр по 259 реальным кейсам из tcm_graph.db + выбор (точка, кластер) по максимуму EIG."""
    def __init__(self, weights_dir: str, tcb_chs: np.ndarray, tcb_adj: np.ndarray, clusters: list, reader=None):
        self.weights_dir = weights_dir
        self.tcb_chs = tcb_chs
        self.tcb_adj = tcb_adj
        self.clusters = clusters
        self.n_acu = len(tcb_chs)

        try:
            from .hyperbolic_router import HyperbolicSemanticRouter
        except ImportError:
            from hyperbolic_router import HyperbolicSemanticRouter
        sem_router = HyperbolicSemanticRouter(weights_dir)
        mer_idx = {m: i for i, m in enumerate(MERIDIANS)}

        db_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights/tcm_graph.db")
        con = sqlite3.connect(db_p)
        rows = con.execute("SELECT id, title, snippet FROM evidence WHERE id LIKE 'ev:nihaixia:%'").fetchall()
        con.close()

        mats = []
        self.case_titles = []
        for idx, (eid, title, snip) in enumerate(rows):
            complaint_part = snip.split("->", 1)[0] if "->" in snip else snip
            mat = sem_router.infer_channels_from_kb(complaint_part, mer_idx)
            if mat is not None and float(np.max(np.abs(mat))) > 1e-4:
                mats.append(mat.astype(np.float32))
                self.case_titles.append(str(title or eid or f"case_{idx}"))

        if not mats:
            mats = [np.zeros((12, 4), dtype=np.float32)]
            self.case_titles = ["neutral"]

        self.H_mats = np.stack(mats, axis=0)  # (N_cases, 12, 4)
        self.n_cases = self.H_mats.shape[0]
        self.belief = np.full(self.n_cases, 1.0 / self.n_cases, dtype=np.float64)

        sub_dirs = np.zeros((len(clusters), 4), dtype=np.float32)
        for ci, c in enumerate(clusters):
            v = np.array(c.get("sub_affinity", [0, 0, 0, 0]), dtype=np.float32)
            n = float(np.linalg.norm(v))
            sub_dirs[ci] = v / n if n > 1e-5 else v

        raw_proj = np.einsum("nmf,kf->nmk", self.H_mats, sub_dirs)
        z_proj = (raw_proj - np.mean(raw_proj, axis=0, keepdims=True)) / (np.std(raw_proj, axis=0, keepdims=True) + 1e-6)
        self.Y_pred = 1.0 / (1.0 + np.exp(-1.5 * z_proj))

        valid = (self.tcb_adj < 1e8).astype(np.int32)
        self.active_pts = [
            i for i in range(self.n_acu)
            if 0 <= int(self.tcb_chs[i]) < 12 and (valid[2 * i].sum() + valid[2 * i + 1].sum() > 0)
        ]
        if not self.active_pts:
            self.active_pts = [i for i in range(self.n_acu) if 0 <= int(self.tcb_chs[i]) < 12]

    @staticmethod
    def entropy_bits(p: np.ndarray) -> float:
        p_pos = p[p > 1e-12]
        return float(-np.sum(p_pos * np.log2(p_pos)))

    def select_optimal_pair(self, visited_pts: set, visited_clusters: set) -> tuple[int, dict, float]:
        h_cur = self.entropy_bits(self.belief)
        levels = np.array([0.0, 0.33, 0.66, 1.0], dtype=np.float64)
        best_eig = -1.0
        best_pt = self.active_pts[0]
        best_c = self.clusters[0]

        for ch in range(12):
            pts_ch = [i for i in self.active_pts if int(self.tcb_chs[i]) == ch and i not in visited_pts]
            if not pts_ch:
                continue
            pt_cand = pts_ch[0]
            for ci, c in enumerate(self.clusters):
                if ci in visited_clusters and len(visited_clusters) < len(self.clusters):
                    continue
                y = self.Y_pred[:, ch, ci].astype(np.float64)
                lik = np.exp(-9.0 * (levels[:, None] - y[None, :]) ** 2)
                lik /= np.maximum(1e-15, np.sum(lik, axis=0, keepdims=True))
                unnorm = lik * self.belief[None, :]
                z = np.sum(unnorm, axis=1, keepdims=True)
                p_y = z[:, 0]
                post = unnorm / np.maximum(1e-15, z)
                h_post = -np.sum(post * np.log2(np.maximum(1e-15, post)), axis=1)
                eig = max(0.0, h_cur - float(np.sum(p_y * h_post)))
                if eig > best_eig:
                    best_eig = eig
                    best_pt = pt_cand
                    best_c = c

        return best_pt, best_c, best_eig

    def update_belief(self, ch: int, cluster_idx: int, intensity: float) -> tuple[float, float, str]:
        h_before = self.entropy_bits(self.belief)
        y = self.Y_pred[:, ch, cluster_idx].astype(np.float64)
        lik = np.exp(-9.0 * (float(intensity) - y) ** 2)
        self.belief = self.belief * lik
        s = float(np.sum(self.belief))
        if s > 1e-15:
            self.belief /= s
        else:
            self.belief = np.full(self.n_cases, 1.0 / self.n_cases, dtype=np.float64)
        h_after = self.entropy_bits(self.belief)
        top_i = int(np.argmax(self.belief))
        return h_before, h_after, self.case_titles[top_i]

    def posterior_state_12x4(self) -> np.ndarray:
        return np.einsum("n,nmf->mf", self.belief.astype(np.float32), self.H_mats)
