#!/usr/bin/env python3
import os
import json
import time
import ctypes
import sqlite3
try:
    from .i18n_bundle import L
except ImportError:
    from i18n_bundle import L
import numpy as np
from typing import List, Dict, Any

_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights"))
_LIB = ctypes.CDLL(os.path.join(_DIR, "libpoincare.so"))

_LIB.poincare_dist.argtypes = [ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.c_int]
_LIB.poincare_dist.restype = ctypes.c_float

_LIB.poincare_knn.argtypes = [
    ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.c_int,
    ctypes.POINTER(ctypes.c_float), ctypes.c_int,
    ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_float),
]
_LIB.poincare_knn.restype = None

_LIB.poincare_train_step.argtypes = [
    ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.c_int,
    ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32),
    ctypes.c_int, ctypes.c_float,
]
_LIB.poincare_train_step.restype = None

class PoincareBallMemory:
    """16D Hyperbolic Memory in Poincaré Ball B^16 (16维庞加莱球双曲记忆体)."""

    def __init__(self, dim: int = 16, swarm_dir: str = _DIR):
        self.dim = dim
        self.swarm_dir = swarm_dir
        self.emb_path = os.path.join(swarm_dir, f"poincare_{dim}d.bin")
        self.meta_path = os.path.join(swarm_dir, f"poincare_{dim}d_meta.json")
        self.emb: np.ndarray = None
        self.id_to_idx: Dict[str, int] = {}
        self.nodes: List[Dict[str, str]] = []

    def train_from_sqlite(self, db_path: str = None, epochs: int = 25, lr: float = 0.08):
        db_path = db_path or os.path.join(self.swarm_dir, "tcm_graph.db")
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        rows = cur.execute("SELECT id, label, name FROM nodes").fetchall()
        self.nodes = [{"id": r[0], "label": r[1], "name": r[2]} for r in rows]
        self.id_to_idx = {n["id"]: i for i, n in enumerate(self.nodes)}
        n_nodes = len(self.nodes)

        src_list, dst_list = [], []
        for s, t in cur.execute("SELECT source, target FROM edges"):
            if s in self.id_to_idx and t in self.id_to_idx:
                src_list.append(self.id_to_idx[s])
                dst_list.append(self.id_to_idx[t])
        conn.close()

        src_arr = np.ascontiguousarray(src_list, dtype=np.int32)
        dst_arr = np.ascontiguousarray(dst_list, dtype=np.int32)
        n_edges = len(src_arr)

        # Инициализируем все точки в крошечном шаре радиуса ~0.04 около центра
        rng = np.random.default_rng(42)
        self.emb = np.ascontiguousarray(rng.normal(0.0, 0.01, size=(n_nodes, self.dim)), dtype=np.float32)

        p_emb = self.emb.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        p_src = src_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))
        p_dst = dst_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))

        t0 = time.perf_counter()
        for ep in range(1, epochs + 1):
            neg_arr = np.ascontiguousarray(rng.integers(0, n_nodes, size=n_edges), dtype=np.int32)
            p_neg = neg_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))
            cur_lr = lr * (1.0 - 0.6 * (ep / epochs))
            _LIB.poincare_train_step(p_emb, n_nodes, self.dim, p_src, p_dst, p_neg, n_edges, cur_lr)

        dt = time.perf_counter() - t0
        self.save()
        print(L("POINCARE_TRAINED", nodes=n_nodes, edges=n_edges, dt=f"{dt:.3f}", kb=os.path.getsize(self.emb_path)//1024))

    def save(self):
        self.emb.tofile(self.emb_path)
        json.dump(self.nodes, open(self.meta_path, "w", encoding="utf-8"), ensure_ascii=False)

    def load(self) -> bool:
        if not (os.path.exists(self.emb_path) and os.path.exists(self.meta_path)):
            return False
        self.nodes = json.load(open(self.meta_path, encoding="utf-8"))
        self.id_to_idx = {n["id"]: i for i, n in enumerate(self.nodes)}
        self.emb = np.ascontiguousarray(np.fromfile(self.emb_path, dtype=np.float32).reshape(len(self.nodes), self.dim))
        return True

    def nearest(self, node_id: str, k: int = 6) -> List[Dict[str, Any]]:
        if node_id not in self.id_to_idx:
            return []
        idx = self.id_to_idx[node_id]
        q = np.ascontiguousarray(self.emb[idx], dtype=np.float32)
        out_ids = np.zeros(k, dtype=np.int32)
        out_dists = np.zeros(k, dtype=np.float32)

        _LIB.poincare_knn(
            self.emb.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            len(self.nodes),
            self.dim,
            q.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            k,
            out_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            out_dists.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        )
        res = []
        for nid, dist in zip(out_ids, out_dists):
            if 0 <= nid < len(self.nodes):
                item = dict(self.nodes[nid])
                item["hyperbolic_dist"] = round(float(dist), 4)
                item["radius"] = round(float(np.linalg.norm(self.emb[nid])), 4)
                res.append(item)
        return res

    def radial_stats(self) -> Dict[str, float]:
        norms = np.linalg.norm(self.emb, axis=1)
        by_label: Dict[str, List[float]] = {}
        for n, r in zip(self.nodes, norms):
            by_label.setdefault(n["label"], []).append(float(r))
        return {k: round(float(np.mean(v)), 4) for k, v in sorted(by_label.items(), key=lambda x: np.mean(x[1]))}


    def hebbian_bind(self, node_ids: List[str], lr: float = 0.04):
        """Pull co-activated nodes closer along Poincaré geodesics (沿测地线拉近共激活节点)."""
        idxs = [self.id_to_idx[nid] for nid in node_ids if nid in self.id_to_idx]
        if len(idxs) < 2:
            return
        src_l, dst_l, neg_l = [], [], []
        n_nodes = len(self.nodes)
        for i in range(len(idxs)):
            for j in range(i + 1, len(idxs)):
                src_l.append(idxs[i])
                dst_l.append(idxs[j])
                neg_l.append((idxs[i] + 137) % n_nodes)
        s_arr = np.ascontiguousarray(src_l, dtype=np.int32)
        d_arr = np.ascontiguousarray(dst_l, dtype=np.int32)
        n_arr = np.ascontiguousarray(neg_l, dtype=np.int32)
        _LIB.poincare_train_step(
            self.emb.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            n_nodes, self.dim,
            s_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            d_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            n_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            len(s_arr), lr,
        )
        self.save()

if __name__ == "__main__":
    mem = PoincareBallMemory(dim=16)
    mem.train_from_sqlite(epochs=30, lr=0.12)

    print(L("POINCARE_HIER_HDR"))
    for lbl, mean_r in mem.radial_stats().items():
        print(L("POINCARE_HIER_ROW", lbl=lbl, r=f"{mean_r:.4f}"))

    # Тест геодезического поиска для травы 知母 (Zhi Mu)
    target = next((n["id"] for n in mem.nodes if "知母" in n["name"]), mem.nodes[0]["id"])
    t0 = time.perf_counter()
    neighbors = mem.nearest(target, k=6)
    dt_us = (time.perf_counter() - t0) * 1e6

    print(L("POINCARE_KNN_HDR", us=f"{dt_us:.1f}", ms=f"{dt_us/1000:.3f}"))
    for nb in neighbors:
        print(f"  d_B={nb['hyperbolic_dist']:<7} | r={nb['radius']:<6} | [{nb['label']}] {nb['name']}")
