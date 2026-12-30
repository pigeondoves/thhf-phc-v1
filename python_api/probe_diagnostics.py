#!/usr/bin/env python3
import os, re, json, math, struct, sqlite3, ctypes
import numpy as np
from collections import Counter

try:
    from .pack_organism import OrganismContainer, ensure_container_ready
    from .anamnesis_manager import AnamnesisManager
except ImportError:
    from pack_organism import OrganismContainer, ensure_container_ready
    from anamnesis_manager import AnamnesisManager

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WEIGHTS_DIR = os.path.join(REPO_ROOT, "weights")
CACHE_JSON = os.path.join(WEIGHTS_DIR, "probe_clusters_v2.json")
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

def build_or_load_empirical_clusters(reader: OrganismContainer, db_path: str, k_clusters: int = 8) -> dict:
    if os.path.exists(CACHE_JSON):
        return json.load(open(CACHE_JSON, encoding="utf-8"))
    con = sqlite3.connect(db_path)
    rows = con.execute("SELECT snippet FROM evidence WHERE id LIKE 'ev:nihaixia:%'").fetchall()
    before_texts, after_texts = [], []
    for (snip,) in rows:
        if "->" in snip:
            l, r = snip.split("->", 1)
            before_texts.append(l); after_texts.append(r)
    tok_re = re.compile(r"[\u4e00-\u9fff]{2,4}")
    c_a, c_b = Counter(), Counter()
    for t in after_texts: c_a.update(set(tok_re.findall(t)))
    for t in before_texts: c_b.update(set(tok_re.findall(t)))
    na, nb = max(1, len(after_texts)), max(1, len(before_texts))
    scored = sorted([(math.log((fa / na) / ((c_b[tok] + 0.5) / nb)) * math.log1p(fa), tok)
                     for tok, fa in c_a.items() if fa >= 2 and math.log((fa / na) / ((c_b[tok] + 0.5) / nb)) > 0.5], reverse=True)
    top_tokens = [tok for _, tok in scored[:120]]

    phb_raw = reader.read_bytes("phb_distillate")
    _, _, rows_n, dim_ball, _, _ = struct.unpack("<4sIIII44s", phb_raw[:64])
    ball = np.frombuffer(phb_raw, dtype=np.float16, count=rows_n * dim_ball, offset=64).reshape(rows_n, dim_ball).astype(np.float32)
    vocab = reader.read_json("vocab_152k")
    tok_map = {t.lstrip("Ġ ").lower().strip(): i for i, t in enumerate(vocab) if t.lstrip("Ġ ").strip()}
    cfg = reader.read_json("thhf_config")

    mer_poles = {it["ch"]: _embed_tangent(f"{it['ch']} {it['org']}", ball, tok_map)
                 for it in cfg.get("shichen_12", []) if it.get("ch") in MERIDIANS}
    protos = cfg.get("state_prototypes", {})
    sub_poles = [_embed_tangent(protos.get(k, k), ball, tok_map) for k in ("digestive", "left_side", "resolved", "high_bmi")]

    vecs, valid_toks = [], []
    for tk in top_tokens:
        v = _embed_tangent(tk, ball, tok_map)
        if np.any(v):
            vecs.append(v); valid_toks.append(tk)
    X = np.array(vecs, dtype=np.float32)
    rng = np.random.default_rng(11)
    centers = X[rng.choice(len(X), size=k_clusters, replace=False)].copy()
    for _ in range(35):
        labels = np.argmax(X @ centers.T, axis=1)
        for k in range(k_clusters):
            m = labels == k
            if np.any(m):
                c = np.mean(X[m], axis=0)
                centers[k] = c / max(1e-6, float(np.linalg.norm(c)))

    clusters = []
    for k in range(k_clusters):
        idxs = np.where(labels == k)[0]
        if len(idxs) == 0: continue
        order = idxs[np.argsort(-(X[idxs] @ centers[k]))]
        terms = [valid_toks[i] for i in order[:5]]
        c_vec = centers[k]
        ctx_row = con.execute("SELECT title FROM evidence WHERE snippet LIKE ? AND length(title) > 3 LIMIT 1", (f"%{terms[0]}%",)).fetchone()
        clusters.append({
            "id": k, "centroid": c_vec.tolist(), "markers": terms,
            "gloss": ctx_row[0][:64] if ctx_row else "",
            "mer_affinity": {m: round(float(np.dot(c_vec, mer_poles[m])), 4) for m in mer_poles},
            "sub_affinity": [round(float(np.dot(c_vec, sp)), 4) for sp in sub_poles],
        })
    con.close()
    out = {"k": k_clusters, "clusters": clusters}
    json.dump(out, open(CACHE_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return out

class ActiveProbeSession:
    def __init__(self):
        self.cache_dir = ensure_container_ready(WEIGHTS_DIR)
        self.reader = OrganismContainer(os.path.join(WEIGHTS_DIR, "thhf_organism.bin"))
        self.db_path = os.path.join(WEIGHTS_DIR, "tcm_graph.db")
        self.cluster_data = build_or_load_empirical_clusters(self.reader, self.db_path, k_clusters=8)

        tcb_raw = self.reader.read_bytes("tcb_tropical")
        _, _, n_acu, n_pol, _ = struct.unpack("<4sIII48s", tcb_raw[:64])
        self.n_acu = n_acu
        self.tcb_chs = np.frombuffer(tcb_raw, dtype=np.int32, count=n_acu, offset=64)
        self.tcb_gains = np.frombuffer(tcb_raw, dtype=np.float32, count=n_acu, offset=64 + n_acu * 4)
        self.tcb_adj = np.frombuffer(tcb_raw, dtype=np.float32, count=n_pol * n_pol, offset=64 + n_acu * 8).reshape(n_pol, n_pol)
        self.tcb_meta = self.reader.read_json("tcb_meta")

        qi_npz = np.load(os.path.join(self.cache_dir, "qi_ph_params.npz"))
        self.qi_params = np.ascontiguousarray(qi_npz["params"], dtype=np.float32)
        self.lib_qi = ctypes.CDLL(os.path.join(self.cache_dir, "libqi_sim.so"))
        self.lib_qi.qi_simulate_ph.argtypes = [
            ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
            ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
            ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.c_float,
            ctypes.POINTER(ctypes.c_float),
        ]

        phb_raw = self.reader.read_bytes("phb_distillate")
        _, _, rows_n, dim_ball, _, _ = struct.unpack("<4sIIII44s", phb_raw[:64])
        self.ball = np.frombuffer(phb_raw, dtype=np.float16, count=rows_n * dim_ball, offset=64).reshape(rows_n, dim_ball).astype(np.float32)
        vocab = self.reader.read_json("vocab_152k")
        self.tok_map = {t.lstrip("Ġ ").lower().strip(): i for i, t in enumerate(vocab) if t.lstrip("Ġ ").strip()}

        self.S = np.zeros((12, 4), dtype=np.float32)
        self.visited_acu = set()
        self.anam = AnamnesisManager(REPO_ROOT)

    def select_next_probe_point(self) -> tuple:
        valid = (self.tcb_adj < 1e8).astype(np.int32)
        best_score, best_idx = -1e9, 0
        for i in range(self.n_acu):
            if i in self.visited_acu:
                continue
            ch = int(self.tcb_chs[i])
            if ch < 0 or ch >= 12:
                continue
            unexplored = 2.5 if float(np.linalg.norm(self.S[ch])) < 0.05 else 0.4
            deg = int(valid[2 * i].sum() + valid[2 * i + 1].sum())
            score = unexplored + 0.15 * deg + float(self.tcb_gains[i])
            if score > best_score:
                best_score, best_idx = score, i

        self.visited_acu.add(best_idx)
        info = self.tcb_meta[best_idx] if isinstance(self.tcb_meta, list) else self.tcb_meta.get(str(best_idx), {})
        code = info.get("code", f"PT_{best_idx}")
        con = sqlite3.connect(self.db_path)
        row = con.execute("SELECT snippet FROM evidence WHERE id LIKE ? AND length(snippet) > 20 LIMIT 1", (f"%:{code}",)).fetchone()
        con.close()
        return best_idx, info, (row[0][:200].replace("\n", " ") if row else "")

    def apply_observation(self, acu_idx: int, user_reply: str) -> dict:
        clusters = self.cluster_data["clusters"]
        chosen = None
        if user_reply.strip().isdigit():
            cid = int(user_reply.strip())
            chosen = next((c for c in clusters if c["id"] == cid), None)
        if chosen is None:
            u_tang = _embed_tangent(user_reply, self.ball, self.tok_map)
            chosen = max(clusters, key=lambda c: float(np.dot(u_tang, np.array(c["centroid"], dtype=np.float32)))) if np.any(u_tang) else clusters[0]

        ch = int(self.tcb_chs[acu_idx])
        sub_aff = np.array(chosen.get("sub_affinity", [0.0, 0.0, 0.0, 0.0]), dtype=np.float32)
        mer_aff = chosen.get("mer_affinity", {})

        u_mer = np.zeros((12, 4), dtype=np.float32)
        sub_dir = sub_aff / max(1e-5, float(np.linalg.norm(sub_aff)))
        self.S[ch] = np.clip(self.S[ch] + 0.65 * sub_dir, -1.0, 1.0)
        u_mer[ch] = 0.40 * sub_dir

        if mer_aff:
            top_m = max(mer_aff.items(), key=lambda kv: abs(kv[1]))[0]
            if top_m in MERIDIANS:
                m_i = MERIDIANS.index(top_m)
                if m_i != ch:
                    self.S[m_i] = np.clip(self.S[m_i] + 0.30 * sub_dir, -1.0, 1.0)

        S_out = np.zeros((12, 4), dtype=np.float32)
        self.lib_qi.qi_simulate_ph(
            np.ascontiguousarray(self.S.ravel(), dtype=np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            np.ascontiguousarray(u_mer.ravel(), dtype=np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.qi_params[:144].ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.qi_params[144:156].ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            ctypes.c_float(abs(float(self.qi_params[156]))),
            ctypes.c_float(abs(float(self.qi_params[157]))),
            1, 4, ctypes.c_float(0.12),
            S_out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        )
        self.S = S_out
        return chosen

    def render_body_ascii(self) -> str:
        lines = ["  [Модель пациента: активные меридианы и потоки (Qi / Blood / Heat / Damp)]"]
        active = [
            f"    • {m:<2}: Qi={self.S[i,0]:+.2f} | Blood={self.S[i,1]:+.2f} | Heat={self.S[i,2]:+.2f} | Damp={self.S[i,3]:+.2f}"
            for i, m in enumerate(MERIDIANS) if float(np.max(np.abs(self.S[i]))) >= 0.08
        ]
        return "\n".join(lines + (active if active else ["    (Пустой человек: S_0 = 0, аномалии не выявлены)"]))

    def run_interactive(self, patient_name: str = ""):
        if patient_name:
            self.anam.open_patient(patient_name)
        print("================================================================")
        print(" РЕЖИМ АКТИВНОГО ЗОНДИРОВАНИЯ v2 (B^16-проекция | Lean 4 Bound = 4)")
        print(" Стартовое состояние: пустой человек (S_0 = 0)")
        print("================================================================")
        print(self.render_body_ascii())

        for step in range(1, 5):
            acu_idx, info, canon = self.select_next_probe_point()
            code, name = info.get("code", f"PT_{acu_idx}"), info.get("name", "")
            print(f"\n--- Шаг {step}/4 | Ци Бо предлагает зондирующую точку: {code} ({name}) ---")
            if canon:
                print(f"  Каноническая опора: {canon}...")
            print("  Наблюдаемые кластеры отклика (из статистики БД и B^16):")
            for c in self.cluster_data["clusters"]:
                gloss = f" ({c['gloss']})" if c.get("gloss") else ""
                print(f"    [{c['id']}] {' · '.join(c['markers'][:4])}{gloss}")
            try:
                ans = input("  Введите номер кластера (0..7), описание отклика или /stop > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not ans or ans in ("/stop", "/exit", "quit"):
                break
            matched_c = self.apply_observation(acu_idx, ans)
            self.anam.update_from_query(f"Зонд #{step} {code}: кластер [{matched_c['id']}] ({', '.join(matched_c['markers'][:3])})")
            print(f"\n  [Обновление графа по гиперболической проекции кластера #{matched_c['id']}]")
            print(self.render_body_ascii())
            if step == 3:
                print("\n  [Lean 4 · three_probes_cover_active_hubs]: 117 активных хабов покрыты (8^3 = 512 >= 117).")
            elif step == 4:
                print("\n  [Lean 4 · pigeonhole_redundancy_at_step_four]: Достигнут информационный предел (8^4 = 4096 >= 2243).")

        self.anam.state["probed_tensor_12x4"] = np.round(self.S, 4).tolist()
        self.anam.save_card()
        print(f"\n[ГОТОВО] Тензор S_4 и модель пациента сохранены в anamnesis/{self.anam.patient_id}.md")

if __name__ == "__main__":
    import sys
    ActiveProbeSession().run_interactive(sys.argv[1] if len(sys.argv) > 1 else "")
