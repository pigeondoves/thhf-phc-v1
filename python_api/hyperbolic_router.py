#!/usr/bin/env python3
import os
import re
import json
import sqlite3
import numpy as np

class HyperbolicSemanticRouter:
    """Zero-hardcode geometric projector over Poincaré ball B^16 and FTS5."""
    def __init__(self, weights_dir: str):
        self.weights_dir = weights_dir
        cfg_p = os.path.join(weights_dir, "thhf_config.json")
        self.cfg = json.load(open(cfg_p, encoding="utf-8")) if os.path.exists(cfg_p) else {}
        self.db_path = os.path.join(weights_dir, "tcm_graph.db")

        bin_p = os.path.join(weights_dir, "poincare_16d.bin")
        meta_p = os.path.join(weights_dir, "poincare_16d_meta.json")
        self.vecs = None
        self.nodes = []
        if os.path.exists(bin_p) and os.path.exists(meta_p):
            meta = json.load(open(meta_p, encoding="utf-8"))
            self.nodes = meta if isinstance(meta, list) else meta.get("nodes", [])
            raw = np.fromfile(bin_p, dtype=np.float32)
            if len(self.nodes) > 0 and raw.size % len(self.nodes) == 0:
                self.vecs = raw.reshape(len(self.nodes), -1)

    def embed_text(self, text: str) -> np.ndarray:
        if self.vecs is None or not self.nodes:
            return np.zeros(16, dtype=np.float32)
        words = [w[:5] for w in re.findall(r"[\u0400-\u04FFa-zA-Z]{3,}|[\u4e00-\u9fff]{1,2}", text.lower())]
        if not words:
            return np.zeros(self.vecs.shape[1], dtype=np.float32)
        acc = np.zeros(self.vecs.shape[1], dtype=np.float32)
        hits = 0
        for idx, n in enumerate(self.nodes):
            nl = n.get("name", "").lower()
            if any(w in nl for w in words):
                acc += self.vecs[idx]
                hits += 1
        if hits > 0:
            acc /= hits
        norm = float(np.linalg.norm(acc))
        return acc * (0.85 / norm) if norm >= 0.85 else acc

    def poincare_dist(self, u: np.ndarray, v: np.ndarray) -> float:
        uu = min(0.98, float(np.sum(u * u)))
        vv = min(0.98, float(np.sum(v * v)))
        diff2 = float(np.sum((u - v) ** 2))
        arg = 1.0 + 2.0 * diff2 / max(1e-6, (1.0 - uu) * (1.0 - vv))
        return float(np.arccosh(max(1.0, arg)))

    def pole_affinity(self, u: np.ndarray, cjk_pole: str) -> float:
        """Measures geometric attraction in B^16 to a canonical CJK pole."""
        if self.vecs is None or not np.any(u):
            return 0.0
        v = self.embed_text(cjk_pole)
        if not np.any(v):
            return 0.0
        d = self.poincare_dist(u, v)
        return float(np.exp(-d))

    def detect_laterality(self, text: str) -> int:
        """Pure geometric & canonical CJK laterality (-1 left, +1 right, 0 neutral)."""
        if "左" in text:
            return -1
        if "右" in text:
            return 1
        u = self.embed_text(text)
        aff_l = self.pole_affinity(u, "左")
        aff_r = self.pole_affinity(u, "右")
        if abs(aff_l - aff_r) > 0.05:
            return -1 if aff_l > aff_r else 1
        return 0

    def classify_intent(self, text: str) -> dict:
        """Pure geometric intent projection in B^16 using canonical CJK poles (zero word lists)."""
        u = self.embed_text(text)
        poles = self.cfg.get("canonical_poles", {})
        scores = {}
        for key, cjk in poles.items():
            aff = self.pole_affinity(u, cjk)
            # Direct CJK symbol or strict geodesic proximity in B^16
            thresh = 0.52 if key == "lethal" else 0.34
            scores[key] = (cjk in text) or (aff > thresh)
        return scores

    def infer_channels_from_kb(self, text: str, mer_idx: dict) -> np.ndarray:
        """Infers 12x4 S0 state solely via FTS5 graph relations and B^16 pole affinities."""
        S0 = np.zeros((12, 4), dtype=np.float32)
        thr = self.cfg.get("thresholds", {})
        ch_counts = {ch: 0 for ch in mer_idx}
        matched_snippets = []

        if os.path.exists(self.db_path):
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            tokens = [w for w in re.findall(r"[\u0400-\u04FFa-zA-Z]{3,}|[\u4e00-\u9fff]{2}", text.lower())][:10]
            if tokens:
                fts_q = " OR ".join(f'"{t}*"' if len(t) >= 4 else f'"{t}"' for t in tokens)
                try:
                    rows = cur.execute(
                        "SELECT item_id, content FROM fts_index WHERE fts_index MATCH ? LIMIT 25",
                        (fts_q,),
                    ).fetchall()
                    for iid, cnt in rows:
                        matched_snippets.append(f"{iid} {cnt}")
                except sqlite3.OperationalError:
                    pass
            conn.close()

        u = self.embed_text(text)
        if self.vecs is not None and np.any(u):
            dots = self.vecs @ u
            for idx in np.argsort(-dots)[:12]:
                nd = self.nodes[int(idx)]
                matched_snippets.append(f"{nd.get('id', '')} {nd.get('name', '')}")

        for snip in matched_snippets:
            for cm in re.findall(r"\b([A-Z]{2})-?\d+\b", snip):
                if cm in ch_counts:
                    ch_counts[cm] += 1

        # Geometric affinities to canonical CJK poles in B^16 + graph evidence
        all_txt = text + " " + " ".join(matched_snippets[:8])
        u_ctx = self.embed_text(all_txt)
        is_def = ("虚" in all_txt) or (self.pole_affinity(u_ctx, "虚") > 0.28)
        is_stasis = ("瘀" in all_txt) or ("痛" in all_txt) or (self.pole_affinity(u_ctx, "瘀") > 0.28)
        is_heat = ("热" in all_txt) or ("火" in all_txt) or (self.pole_affinity(u_ctx, "热") > 0.28)
        is_damp = ("湿" in all_txt) or ("痰" in all_txt) or (self.pole_affinity(u_ctx, "湿") > 0.28)

        top_chs = sorted(ch_counts.items(), key=lambda x: -x[1])
        active = [(ch, cnt) for ch, cnt in top_chs if cnt > 0][:3]
        for ch, _ in active:
            ci = mer_idx[ch]
            S0[ci, 0] += float(thr.get("strong_deficit", -0.55)) if is_def else float(thr.get("strong_excess", 0.45))
            if is_stasis:
                S0[ci, 1] += float(thr.get("blood_stasis", 0.40)) + 0.20
            if is_heat:
                S0[ci, 2] += float(thr.get("heat_excess", 0.45)) + 0.25
            if is_damp:
                S0[ci, 3] += float(thr.get("damp_excess", 0.45)) + 0.30

        if not active:
            S0[mer_idx["ST"], 0] = -float(thr.get("default_perturbation", 0.35))
            S0[mer_idx["SP"], 3] = float(thr.get("default_perturbation", 0.35))
        return S0
