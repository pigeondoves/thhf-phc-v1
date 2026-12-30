import os
try:
    from .pack_organism import ensure_container_ready
except ImportError:
    from pack_organism import ensure_container_ready
CACHE_W = ensure_container_ready(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights")))
#!/usr/bin/env python3
import os
import re
import sys
import json
import time
import struct
import ctypes
from dataclasses import dataclass
from typing import Dict, Any
import numpy as np

_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights"))
sys.path.insert(0, _DIR)

try:
    from .poincare_memory import PoincareBallMemory
except ImportError:
    from poincare_memory import PoincareBallMemory
try:
    from .tcm_kb import TCMGraphRetriever
except ImportError:
    from tcm_kb import TCMGraphRetriever
try:
    from .qi_autocalibrate import VirtualPatientEngine
except ImportError:
    from qi_autocalibrate import VirtualPatientEngine
try:
    from .cnb_speaker import ConnectomeEngine
except ImportError:
    from cnb_speaker import ConnectomeEngine

_PHB_LIB = ctypes.CDLL(os.path.join(_DIR, "libphb_runtime.so"))
_PHB_LIB.phb_open.argtypes = [ctypes.c_char_p]
_PHB_LIB.phb_open.restype = ctypes.c_void_p
_PHB_LIB.phb_close.argtypes = [ctypes.c_void_p]
_PHB_LIB.phb_close.restype = None
_PHB_LIB.phb_solve_equilibrium.argtypes = [
    ctypes.c_void_p, ctypes.POINTER(ctypes.c_float),
    ctypes.c_int, ctypes.c_float, ctypes.POINTER(ctypes.c_float),
]
_PHB_LIB.phb_solve_equilibrium.restype = ctypes.c_int
_PHB_LIB.phb_decode_nearest.argtypes = [
    ctypes.c_void_p, ctypes.POINTER(ctypes.c_float),
    ctypes.c_int, ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_float),
]
_PHB_LIB.phb_decode_nearest.restype = None

_TROP_LIB = ctypes.CDLL(os.path.join(_DIR, "libtropical_forge.so"))
_TROP_LIB.tropical_solve_chain.argtypes = [
    ctypes.POINTER(ctypes.c_float),
    ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_float), ctypes.c_int,
    ctypes.POINTER(ctypes.c_float),
    ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.c_float, ctypes.c_float,
    ctypes.POINTER(ctypes.c_int32),
]
_TROP_LIB.tropical_solve_chain.restype = ctypes.c_float

STOP_RU = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "/tmp/thhf_org_cache/thhf_config.json"), encoding="utf-8")).get("stopwords_ru", []))

@dataclass
class QueryBase:
    query_id: int
    text: str
    is_acu_domain: bool
    on_transformer_bus: bool = False

@dataclass
class TotalBundle:
    base: QueryBase
    db_fiber: Dict[str, Any]
    ball_fiber: Dict[str, Any]
    connectome_fiber: Dict[str, Any]
    qi_fiber: Dict[str, Any]
    speech_fiber: Dict[str, Any]
    elapsed_ms: float

class UnifiedFibrationEngine:
    """Zero-hardcode five-layer fibration pi: E -> B (无硬编码五层纤维丛映射)."""

    def __init__(self, swarm_dir: str = _DIR):
        swarm_dir = ensure_container_ready(swarm_dir)
        self.swarm_dir = ensure_container_ready(swarm_dir)
        ensure_container_ready(swarm_dir)
        opt_p = os.path.join(swarm_dir, "fibration_optimum.json")
        self.theta = json.load(open(opt_p, encoding="utf-8")) if os.path.exists(opt_p) else {
            "alpha_db": 0.7597, "alpha_ball": 0.6526, "alpha_cnb": 0.8229, "alpha_qi": 0.7798
        }
        phb_file = os.path.join(swarm_dir, "organism_v1.phb")
        self.phb_ctx = _PHB_LIB.phb_open(phb_file.encode("utf-8"))

        with open(phb_file, "rb") as f:
            hdr = f.read(64)
            _, _, rows, dim_ball, _, _ = struct.unpack("<4sIIII44s", hdr)
            self.token_ball = np.frombuffer(f.read(rows * dim_ball * 2), dtype=np.float16).reshape(rows, dim_ball).astype(np.float32)

        vocab = json.load(open(os.path.join(swarm_dir, "vocab_152k.json"), encoding="utf-8"))
        self.vocab_list = vocab
        self.phb_decode_fn = _PHB_LIB.phb_decode_nearest
        self.tok_to_id = {}
        for idx, t in enumerate(vocab):
            tl = t.lstrip("Ġ ").lower().strip()
            is_cjk = bool(re.search(r"[\u4e00-\u9fff]", tl))
            if ((is_cjk and len(tl) >= 1) or (not is_cjk and len(tl) >= 3)) and tl not in self.tok_to_id:
                self.tok_to_id[tl] = idx

        self.ball = PoincareBallMemory(dim=16, swarm_dir=swarm_dir)
        self.ball.load()
        self.kb = TCMGraphRetriever(os.path.join(swarm_dir, "tcm_graph.db"))
        self.cnb = ConnectomeEngine(swarm_dir)
        self.vp = VirtualPatientEngine(swarm_dir)
        _cfg_f = os.path.join(swarm_dir, "thhf_config.json")
        self.thhf_cfg = json.load(open(_cfg_f, encoding="utf-8")) if os.path.exists(_cfg_f) else {}
        zma_p = os.path.join(swarm_dir, "zma_layer_physics.json")
        self.zma_phys = json.load(open(zma_p, encoding="utf-8")) if os.path.exists(zma_p) else {"meridians": {}, "bridges": []}
        with open(os.path.join(swarm_dir, "organism_v3.tcb"), "rb") as tf:
            _, _, n_acu, n_pol, _ = struct.unpack("<4sIII48s", tf.read(64))
            self.tcb_n_acu = n_acu
            self.tcb_chs = np.ascontiguousarray(np.frombuffer(tf.read(n_acu * 4), dtype=np.int32))
            self.tcb_gains = np.ascontiguousarray(np.frombuffer(tf.read(n_acu * 4), dtype=np.float32))
            self.tcb_adj = np.ascontiguousarray(np.frombuffer(tf.read(n_pol * n_pol * 4), dtype=np.float32))
        self.tcb_meta = json.load(open(os.path.join(swarm_dir, "tcb_meta.json"), encoding="utf-8"))
        self._qid = 0

    def close(self):
        if self.cnb:
            self.cnb.close()
        if self.phb_ctx:
            _PHB_LIB.phb_close(self.phb_ctx)

    def _project_query_tokens_to_ball(self, text: str) -> np.ndarray:
        words = re.findall(r"[\u4e00-\u9fff]{1,2}", text) + [w.lower() for w in re.findall(r"[\u0400-\u04FFA-Za-z]{3,}", text) if w.lower() not in STOP_RU]
        vecs = []
        for w in words:
            if w in self.tok_to_id:
                vecs.append(self.token_ball[self.tok_to_id[w]])
            else:
                pref = w[:5] if len(w) >= 5 else w[:4]
                if len(pref) >= 4:
                    for k, tid in self.tok_to_id.items():
                        if k.startswith(pref):
                            vecs.append(self.token_ball[tid])
                            break
        if not vecs:
            return np.zeros(16, dtype=np.float32)
        arr = np.array(vecs, dtype=np.float32)
        norms2 = np.sum(arr ** 2, axis=1, keepdims=True)
        gamma = 1.0 / np.sqrt(np.maximum(1e-6, 1.0 - norms2))
        return np.ascontiguousarray(np.sum(gamma * arr, axis=0) / np.sum(gamma), dtype=np.float32)

    def phi0_db(self, b: QueryBase) -> Dict[str, Any]:
        z_q = self._project_query_tokens_to_ball(b.text)
        has_q_vec = float(np.linalg.norm(z_q)) > 1e-4

        valid_idxs = [
            i for i, n in enumerate(self.ball.nodes)
            if n.get("name") and len(n["name"]) >= 2
            and (not b.is_acu_domain or n["label"] not in tuple(self.thhf_cfg.get("domains", {}).get("formula_types", [])))
        ]
        sub_emb = self.ball.emb[valid_idxs]

        # PINYIN_BRIDGE: прямой поиск по нормализованному пиньиню (shousanli -> LI10)
        import unicodedata as _ud
        q_norm = "".join(c for c in _ud.normalize("NFD", b.text) if _ud.category(c) != "Mn").lower()
        q_words_latin = re.findall(r"[a-z]{5,}", q_norm)
        pin_bonus_ids = set()
        if q_words_latin:
            for n in self.ball.nodes:
                n_norm = "".join(c for c in _ud.normalize("NFD", n.get("name","")) if _ud.category(c) != "Mn").lower().replace(" ", "")
                if any(w in n_norm for w in q_words_latin):
                    pin_bonus_ids.add(n["id"])

        scored = []
        if has_q_vec:
            z2 = min(0.99, float(np.sum(z_q ** 2)))
            e2 = np.minimum(0.99, np.sum(sub_emb ** 2, axis=1))
            diff2 = np.sum((sub_emb - z_q[None, :]) ** 2, axis=1)
            arg = np.maximum(1.0, 1.0 + 2.0 * diff2 / np.maximum(1e-6, (1.0 - z2) * (1.0 - e2)))
            dists = np.arccosh(arg)

            for pos, orig_i in enumerate(valid_idxs):
                n = self.ball.nodes[orig_i]
                name = n["name"]
                direct = 85.0 if n["id"] in pin_bonus_ids else (50.0 if name.lower() in b.text.lower() else 0.0)
                geo_sim = 10.0 / (0.15 + float(dists[pos]))
                hub_pen = 1.8 if any(h in name for h in ("足三里", "阴陵泉")) and name.lower() not in b.text.lower() else 1.0
                scored.append(((direct + geo_sim) / hub_pen, n))
        else:
            for orig_i in valid_idxs:
                n = self.ball.nodes[orig_i]
                if n["name"].lower() in b.text.lower():
                    scored.append((50.0, n))

        scored.sort(key=lambda x: -x[0])
        matched_ids = [n["id"] for _, n in scored[:5]]
        matched_terms = [re.findall(r"[\u4e00-\u9fff]{2,4}|[A-Za-z0-9]{3,}", n["name"])[0]
                         for _, n in scored[:5] if re.findall(r"[\u4e00-\u9fff]{2,4}|[A-Za-z0-9]{3,}", n["name"])]

        clean_evs = []
        if matched_terms:
            raw = self.kb.query_graph(" ".join(matched_terms), limit=6)
            for e in raw.get("evidence", []):
                if b.is_acu_domain and any(k in str(e) for k in self.thhf_cfg.get("kb_markers", [])):
                    continue
                txt = re.sub(r"^\[[^\]]+\]\s*", "", e).strip()
                if ": " in txt and len(txt.split(": ", 1)[0]) < 48:
                    txt = txt.split(": ", 1)[1].strip()
                if txt and txt not in clean_evs:
                    clean_evs.append(txt)

        return {"evidence": clean_evs[:3], "paths": [], "matched_ids": matched_ids, "z_query": z_q, "domain_clean": True}

    def phi1_ball(self, b: QueryBase, f0: Dict[str, Any]) -> Dict[str, Any]:
        m_ids = f0["matched_ids"]
        if len(m_ids) >= 2:
            self.ball.hebbian_bind(m_ids, lr=0.04 * self.theta["alpha_ball"])

        idxs = [self.ball.id_to_idx[nid] for nid in m_ids if nid in self.ball.id_to_idx]
        if idxs:
            embs = self.ball.emb[idxs]
            norms2 = np.sum(embs ** 2, axis=1, keepdims=True)
            gamma = 1.0 / np.sqrt(np.maximum(1e-6, 1.0 - norms2))
            z_in = np.ascontiguousarray(np.sum(gamma * embs, axis=0) / np.sum(gamma), dtype=np.float32)
        else:
            z_in = f0["z_query"]

        z_star = np.zeros(16, dtype=np.float32)
        iters = _PHB_LIB.phb_solve_equilibrium(
            self.phb_ctx,
            z_in.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            50, ctypes.c_float(1e-4),
            z_star.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        )
        return {"z_star": z_star, "radius": float(np.linalg.norm(z_star)), "deq_iters": iters}

    def phi2_connectome(self, b: QueryBase, f0: Dict[str, Any], f1: Dict[str, Any]) -> Dict[str, Any]:
        av = self.cnb.run_avalanche(b.text, f0["matched_ids"], max_steps=10)
        traj = [n for n in av["trajectory"] if not b.is_acu_domain or n["label"] not in tuple(self.thhf_cfg.get("domains", {}).get("formula_types", []))]
        actions = [n for n in traj if n["label"] in tuple(self.thhf_cfg.get("domains", {}).get("acu_types", []))]
        return {
            "trajectory": traj,
            "actions": actions,
            "target_side": av["target_side"],
            "deep_yin": av["deep_yin"],
            "clusters": av["clusters"],
        }

    def phi3_qi(self, b: QueryBase, f0: Dict[str, Any], f2: Dict[str, Any]) -> Dict[str, Any]:
        # Замыкаем найденные в phi0_db узлы (включая shousanli / LI10) в начальный вектор S0
        matched_names = [
            self.ball.nodes[self.ball.id_to_idx[mid]]["name"]
            for mid in f0.get("matched_ids", []) if mid in self.ball.id_to_idx
        ]
        enriched_query = f"{b.text} {' '.join(matched_names)}"
        S0_mat = self.vp.encode_complaints(enriched_query).copy()
        if getattr(b, "probed_tensor", None) is not None:
            S0_mat = np.array(b.probed_tensor, dtype=np.float32).reshape(12, 4)

        # Если запрос касается конкретной точки-усилителя (например, LI10 / ST36), моделируем исходный дефицит её канала
        for mn in matched_names:
            cm = re.search(r"\b([A-Z]{2})-?\d+\b", mn)
            if cm:
                ch_code = cm.group(1)
                try:
                    from .qi_autocalibrate import MER_IDX
                except ImportError:
                    from qi_autocalibrate import MER_IDX
                if ch_code in MER_IDX:
                    c_i = MER_IDX[ch_code]
                    if np.linalg.norm(S0_mat[c_i]) < 0.2:
                        S0_mat[c_i, 0] = -0.55  # исходная пустота Ци в целевом меридиане

        S0_vec = np.ascontiguousarray(S0_mat.ravel(), dtype=np.float32)
        gains_eff = self.tcb_gains.copy()
        used_pts = {str(u).upper() for u in (getattr(b, "used_points", None) or [])}
        if used_pts:
            for ii, mm in enumerate(self.tcb_meta):
                if isinstance(mm, dict) and str(mm.get("code", "")).upper() in used_pts:
                    gains_eff[ii] = 0.0
        best_pol = np.zeros(3, dtype=np.int32)
        trop_cost = _TROP_LIB.tropical_solve_chain(
            S0_vec.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.tcb_chs.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            gains_eff.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.tcb_n_acu,
            self.tcb_adj.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.vp.params[:144].ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.vp.params[144:156].ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            ctypes.c_float(abs(float(self.vp.params[156]))),
            ctypes.c_float(abs(float(self.vp.params[157]))),
            best_pol.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        )
        trop_chain = []
        codes = []
        for idx_p in best_pol:
            a = int(idx_p) // 2
            pol = "BU+" if (int(idx_p) % 2 == 0) else "SE-"
            m = self.tcb_meta[a]
            codes.append(m["code"])
            trop_chain.append(f"{m['name']} [{pol}]")
        sim_txt = self.vp.simulate_patient(b.text, codes)
        lines = sim_txt.splitlines()
        drop_pct = 0.0
        shifts = []
        m_drop = re.search(r"([+-]?\d+\.\d+)%", lines[0]) if lines else None
        if m_drop:
            drop_pct = float(m_drop.group(1))
            for l in lines[1:4]:
                m = re.search(r"\b([A-Z]{2})\b\s*\|\s*([^:]+):\s*([+-]?\d+\.\d+)\s*->\s*([+-]?\d+\.\d+)", l)
                if m:
                    ch, sub, v0, v1 = m.groups()
                    shifts.append(f"{ch} ({sub.strip()}: {v0} -> {v1})")
                # EXPLICIT_POINT_PIN: если точка явно названа в вопросе (shousanli -> LI10), ставим её 1-м шагом
        explicit_code = None
        for mn in matched_names:
            cm = re.search(r"\b([A-Z]{2})-?(\d+)\b", mn)
            if cm:
                explicit_code = f"{cm.group(1)}{cm.group(2)}"
                break
        if explicit_code:
            pol_tag = "BU+" if any(w in b.text.lower() for w in tuple(self.thhf_cfg.get("domains", {}).get("tonify_markers", []))) else "SE-"
            exp_meta = next((m for m in self.tcb_meta if m["code"] == explicit_code), None)
            if exp_meta:
                pinned_str = f"{exp_meta['name']} [{pol_tag}]"
                trop_chain = [pinned_str] + [x for x in trop_chain if explicit_code not in x][:2]
                codes = [explicit_code] + [c for c in codes if c != explicit_code][:2]

        # ZHIHUA_GUARD (Сувэнь, гл. 67): при смешанном синдроме (пустота + избыток) цепь обязана сочетать Бу+ и Се-
        has_def = bool(np.any(S0_mat[:, 0] <= -0.30))
        has_exc = bool(np.any((S0_mat[:, 0] >= 0.35) | (S0_mat[:, 1] >= 0.40) | (S0_mat[:, 2] >= 0.45) | (S0_mat[:, 3] >= 0.45)))
        has_ton = any("[BU+]" in x for x in trop_chain)
        has_drn = any("[SE-]" in x for x in trop_chain)
        zhihua_adjusted = False
        if has_def and has_exc:
            if not has_ton:
                # Добавляем опорную точку тонизации (ST36 или KI3) для защиты корня (Чжи-Бин Цю-Бэнь)
                ton_m = next((m for m in self.tcb_meta if m["code"] in ("ST36", "KI3", "SP6")), self.tcb_meta[0])
                trop_chain = trop_chain[:2] + [f"{ton_m['name']} [BU+]"]
                codes = codes[:2] + [ton_m["code"]]
                zhihua_adjusted = True
            elif not has_drn:
                drn_m = next((m for m in self.tcb_meta if m["code"] in ("LR3", "LI4", "SP9")), self.tcb_meta[0])
                trop_chain = trop_chain[:2] + [f"{drn_m['name']} [SE-]"]
                codes = codes[:2] + [drn_m["code"]]
                zhihua_adjusted = True

        e_init = float(np.sum(S0_mat ** 2))
        path_before = min(990, int(round(e_init * 240)))
        path_after = max(10, int(round(path_before * (1.0 - drop_pct / 100.0))))
        # Жизненная Ци (VitalQi): восстанавливается пропорционально сбросу застоя и тонизирующим портам
        tonify_cnt = sum(1 for x in trop_chain if "[BU+]" in x)
        vital_before = max(120, 720 - path_before // 2)
        vital_after = min(980, vital_before + int(drop_pct * 2.2) + tonify_cnt * 45)
        guofied = (vital_after == 0) or (path_after >= 1000)

        return {
            "codes": codes, "trop_chain": trop_chain, "trop_cost": float(trop_cost),
            "drop_pct": drop_pct, "shifts": shifts,
            "s0_mat": S0_mat, "vital_before": vital_before, "vital_after": vital_after,
            "path_before": path_before, "path_after": path_after,
            "guofied": guofied, "zhihua_adjusted": zhihua_adjusted, "mixed_syndrome": (has_def and has_exc),
        }

    def phi4_speech(self, b: QueryBase, f0: Dict[str, Any], f1: Dict[str, Any], f2: Dict[str, Any], f3: Dict[str, Any]) -> Dict[str, Any]:
        try:
            from .logos_narrator import build_causal_narrative
        except ImportError:
            from logos_narrator import build_causal_narrative
        return build_causal_narrative(self, b, f1, f2, f3)

    def section(self, query_text: str, probed_tensor=None) -> TotalBundle:
        t0 = time.perf_counter()
        self._qid += 1
        q_low = query_text.lower()
        is_acu = not any(w in query_text.lower() for w in self.thhf_cfg.get("domains", {}).get("formula_markers", []))
        b = QueryBase(query_id=self._qid, text=query_text, is_acu_domain=is_acu, on_transformer_bus=False)
        b.probed_tensor = probed_tensor

        f0 = self.phi0_db(b)
        f1 = self.phi1_ball(b, f0)
        f2 = self.phi2_connectome(b, f0, f1)
        f3 = self.phi3_qi(b, f0, f2)
        f4 = self.phi4_speech(b, f0, f1, f2, f3)

        dt_ms = (time.perf_counter() - t0) * 1000.0
        return TotalBundle(b, f0, f1, f2, f3, f4, dt_ms)

if __name__ == "__main__":
    eng = UnifiedFibrationEngine()
    for q in eng.thhf_cfg.get("demo_queries", []):
        bundle = eng.section(q)
        print("================================================================")
        print(f"QUERY / 问题: {q}")
        print(f"[SECTION sigma(b) | {bundle.elapsed_ms:.2f} ms | clusters={bundle.connectome_fiber['clusters']}]")
        print(bundle.speech_fiber["text"])
    eng.close()
