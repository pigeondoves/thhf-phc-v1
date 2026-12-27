#!/usr/bin/env python3
import os
import json
import time
import ctypes
import numpy as np

_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights"))
_CNB_LIB = ctypes.CDLL(os.path.join(_DIR, "libcnb_runtime.so"))

_CNB_LIB.cnb_open.argtypes = [ctypes.c_char_p]
_CNB_LIB.cnb_open.restype = ctypes.c_void_p

_CNB_LIB.cnb_close.argtypes = [ctypes.c_void_p]
_CNB_LIB.cnb_close.restype = None

_CNB_LIB.cnb_avalanche_walk.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
    ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_uint32,
    ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int32),
]
_CNB_LIB.cnb_avalanche_walk.restype = ctypes.c_int

class ConnectomeEngine:
    """CNB2 Connectome Runtime: executes synaptic avalanches across 32 hyperbolic columns (CNB2 联结组突触雪崩运行时)."""

    def __init__(self, swarm_dir: str = _DIR):
        self.cnb_path = os.path.join(swarm_dir, "organism_v2.cnb").encode("utf-8")
        self.meta_path = os.path.join(swarm_dir, "cnb_nodes_meta.json")
        self.ctx = _CNB_LIB.cnb_open(self.cnb_path)
        assert self.ctx, "Failed to load organism_v2.cnb (无法加载 organism_v2.cnb)"
        self.nodes = json.load(open(self.meta_path, encoding="utf-8"))
        self.id_to_cnb = {n["id"]: i for i, n in enumerate(self.nodes)}

    def close(self):
        if self.ctx:
            _CNB_LIB.cnb_close(self.ctx)
            self.ctx = None

    def run_avalanche(self, query: str, matched_ids: list, max_steps: int = 12) -> dict:
        t0 = time.perf_counter()
        q_low = query.lower()

        # Определяем латеральный вектор (болезнь слева -> тянем вправо и наоборот)
        try:
            from .hyperbolic_router import HyperbolicSemanticRouter
        except ImportError:
            from hyperbolic_router import HyperbolicSemanticRouter
        if not hasattr(self, "_hrouter"):
            self._hrouter = HyperbolicSemanticRouter(os.path.dirname(os.fsdecode(self.cnb_path)))
        target_side = self._hrouter.detect_laterality(query)
        markers = json.load(open(os.path.join(os.path.dirname(os.fsdecode(self.cnb_path)), "thhf_config.json"), encoding="utf-8")).get("cnb_markers", [])
        deep_yin = 1 if any(w in q_low for w in markers) else 0

        seeds = [self.id_to_cnb[nid] for nid in matched_ids if nid in self.id_to_cnb]
        if not seeds:
            # Ищем совпадения прямо среди нейронов CNB2 (включая скрытые оси из невязок)
            for i, n in enumerate(self.nodes):
                if n["name"] in query:
                    seeds.append(i)
                if len(seeds) >= 4:
                    break
        if not seeds:
            seeds = [0, 1]

        seed_arr = np.ascontiguousarray(seeds, dtype=np.int32)
        out_ids = np.zeros(max_steps, dtype=np.int32)
        out_cls = np.zeros(max_steps, dtype=np.int32)
        u_seed = int(time.time_ns() & 0xFFFFFFFF)

        fired_n = _CNB_LIB.cnb_avalanche_walk(
            self.ctx,
            seed_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), len(seed_arr),
            target_side, deep_yin, max_steps, u_seed,
            out_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            out_cls.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        )
        dt_us = (time.perf_counter() - t0) * 1e6

        trajectory = []
        visited_clusters = []
        for idx, cid in zip(out_ids[:fired_n], out_cls[:fired_n]):
            node = self.nodes[int(idx)]
            trajectory.append(node)
            if int(cid) not in visited_clusters:
                visited_clusters.append(int(cid))

        return {
            "dt_us": dt_us,
            "target_side": target_side,
            "deep_yin": deep_yin,
            "trajectory": trajectory,
            "clusters": visited_clusters,
        }
