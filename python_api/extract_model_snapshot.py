#!/usr/bin/env python3
import io
import os
import json
import struct
import hashlib
import numpy as np

try:
    from .pack_organism import OrganismContainer
except ImportError:
    from pack_organism import OrganismContainer

WEIGHTS_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights"))
BIN_PATH = os.path.join(WEIGHTS_DIR, "thhf_organism.bin")
OUT_JSON = os.path.join(WEIGHTS_DIR, "model_snapshot_lean.json")

def extract_all():
    reader = OrganismContainer(BIN_PATH)
    expected_sections = {
        "poincare_bin", "poincare_meta", "phb_distillate", "vocab_152k",
        "cnb_connectome", "cnb_meta", "tcb_tropical", "tcb_meta",
        "qi_params", "zma_physics", "suwen_canon", "thhf_config"
    }
    actual_sections = set(reader.toc.keys())
    unknown = actual_sections - expected_sections
    assert not unknown, f"Обнаружены неучтённые секции в контейнере: {unknown}"

    # 1. Разбор cnb_connectome (CnbHeaderV2 из connectome_cnb.c)
    cnb_raw = reader.read_bytes("cnb_connectome")
    cnb_hdr_fmt = "<4sIIIIIfffffff8s"
    cnb_hdr_sz = struct.calcsize(cnb_hdr_fmt)
    assert cnb_hdr_sz == 60, f"Неверный размер CnbHeaderV2: {cnb_hdr_sz}"
    (magic_cnb, ver_cnb, n_nodes, n_edges, n_clusters, dim_ball,
     sw_p, ei_bal, rec_depth, spike_temp, sparsity, bilateral_lr,
     deep_yin_gate, _) = struct.unpack(cnb_hdr_fmt, cnb_raw[:cnb_hdr_sz])
    assert magic_cnb == b"CNB2", f"Неверный magic CNB: {magic_cnb}"

    off = cnb_hdr_sz
    emb_bytes = n_nodes * dim_ball * 4
    emb = np.frombuffer(cnb_raw, dtype=np.float32, count=n_nodes * dim_ball, offset=off).reshape(n_nodes, dim_ball)
    off += emb_bytes
    cluster_id = np.frombuffer(cnb_raw, dtype=np.int32, count=n_nodes, offset=off)
    off += n_nodes * 4
    side_lr = np.frombuffer(cnb_raw, dtype=np.int8, count=n_nodes, offset=off)
    off += n_nodes * 1
    row_ptr = np.frombuffer(cnb_raw, dtype=np.int32, count=n_nodes + 1, offset=off)
    off += (n_nodes + 1) * 4
    col_idx = np.frombuffer(cnb_raw, dtype=np.int32, count=n_edges, offset=off)
    off += n_edges * 4
    cnb_weights = np.frombuffer(cnb_raw, dtype=np.float32, count=n_edges, offset=off)
    off += n_edges * 4
    assert off == len(cnb_raw), f"Непрочитанный хвост в cnb_connectome: {len(cnb_raw) - off} байт"

    # 2. Разбор tcb_tropical (fibration_core.py + tropical_forge.c)
    tcb_raw = reader.read_bytes("tcb_tropical")
    magic_tcb, ver_tcb, n_acu, n_pol, _ = struct.unpack("<4sIII48s", tcb_raw[:64])
    assert magic_tcb == b"TCB3", f"Неверный magic TCB: {magic_tcb}"
    assert n_pol == 2 * n_acu, f"Нарушена полярность: {n_pol} != 2 * {n_acu}"
    t_off = 64
    tcb_chs = np.frombuffer(tcb_raw, dtype=np.int32, count=n_acu, offset=t_off)
    t_off += n_acu * 4
    tcb_gains = np.frombuffer(tcb_raw, dtype=np.float32, count=n_acu, offset=t_off)
    t_off += n_acu * 4
    tcb_adj = np.frombuffer(tcb_raw, dtype=np.float32, count=n_pol * n_pol, offset=t_off).reshape(n_pol, n_pol)
    t_off += n_pol * n_pol * 4
    assert t_off == len(tcb_raw), f"Непрочитанный хвост в tcb_tropical: {len(tcb_raw) - t_off} байт"

    valid_coords = np.argwhere(tcb_adj < 1e8)
    all_surviving_edges = [
        {
            "src": int(u),
            "dst": int(v),
            "w_milli": max(1, int(round(float(tcb_adj[u, v]) * 1000)))
        }
        for u, v in valid_coords
    ]
    all_surviving_edges.sort(key=lambda e: (e["w_milli"], e["src"], e["dst"]))

    # 3. Разбор qi_params (qi_ph_params.npz из qi_sim.c)
    qi_npz = np.load(io.BytesIO(reader.read_bytes("qi_params")))
    qi_keys = sorted(qi_npz.files)
    qi_dict = {}
    for k in qi_keys:
        arr = qi_npz[k]
        qi_dict[k] = arr.tolist() if arr.ndim > 0 else float(arr)

    # 4. Метаданные и физика слоёв
    cnb_meta = reader.read_json("cnb_meta")
    tcb_meta = reader.read_json("tcb_meta")
    zma_physics = reader.read_json("zma_physics")

    # Матрица смежности активного подграфа точек (n_acu x n_acu) из CNB2
    acu_indices = [i for i, item in enumerate(cnb_meta) if isinstance(item, dict) and item.get("label") == "Acupoint"]
    acu_set = {nid: idx for idx, nid in enumerate(acu_indices)}
    acu_cnb_edges = []
    for u_local, nid in enumerate(acu_indices):
        for e_idx in range(int(row_ptr[nid]), int(row_ptr[nid + 1])):
            dst_nid = int(col_idx[e_idx])
            if dst_nid in acu_set:
                acu_cnb_edges.append({
                    "src_acu": u_local,
                    "dst_acu": acu_set[dst_nid],
                    "w_milli": int(round(float(cnb_weights[e_idx]) * 1000))
                })

    snapshot = {
        "schema_version": "thhf_lean_snapshot_v1",
        "source_container": os.path.basename(BIN_PATH),
        "section_sha256": {k: v[2] for k, v in reader.toc.items()},
        "cnb_header": {
            "n_nodes": int(n_nodes),
            "n_edges": int(n_edges),
            "n_clusters": int(n_clusters),
            "dim_ball": int(dim_ball),
            "bilateral_lr": float(bilateral_lr),
            "deep_yin_gate": float(deep_yin_gate),
            "ei_balance": float(ei_bal),
            "sparsity": float(sparsity),
        },
        "tcb_header": {
            "n_acu": int(n_acu),
            "n_pol": int(n_pol),
            "surviving_edges_total": len(all_surviving_edges),
            "acu_channels": tcb_chs.tolist(),
            "acu_gains_milli": [int(round(float(g) * 1000)) for g in tcb_gains],
        },
        "qi_ph_keys": qi_keys,
        "qi_ph_params": qi_dict,
        "zma_physics": zma_physics,
        "acu_cnb_edges": acu_cnb_edges,
        "tcb_surviving_edges": all_surviving_edges,
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    print(f"[OK] Извлечено в {OUT_JSON} ({os.path.getsize(OUT_JSON) / 1024:.1f} KB)")
    print(f"  CNB2: nodes={n_nodes}, edges={n_edges}, acu_sub_edges={len(acu_cnb_edges)}, bilateral_lr={bilateral_lr:.4f}")
    print(f"  TCB3: n_acu={n_acu}, n_pol={n_pol}, surviving_edges={len(all_surviving_edges)} (полная выгрузка, 0 потерь)")
    print(f"  QI_PH keys: {qi_keys}")

if __name__ == "__main__":
    extract_all()
