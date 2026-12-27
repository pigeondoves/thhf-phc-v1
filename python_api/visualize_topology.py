#!/usr/bin/env python3
import os
import json
import struct
import numpy as np
try:
    from .pack_organism import OrganismContainer
except ImportError:
    from pack_organism import OrganismContainer

API_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(API_DIR, ".."))
BIN_PATH = os.path.join(ROOT_DIR, "weights/thhf_organism.bin")
OUT_HTML = os.path.join(ROOT_DIR, "organism_topology.html")

def build_topology_html():
    reader = OrganismContainer(BIN_PATH)
    total_bytes = os.path.getsize(BIN_PATH)

    # 1. Разметка секций контейнера
    toc_list = []
    for name, (off, sz, sha) in sorted(reader.toc.items(), key=lambda x: x[1][0]):
        toc_list.append({
            "name": name,
            "offset": off,
            "size": sz,
            "pct": round(sz / max(1, total_bytes) * 100, 2),
            "sha": sha[:16]
        })

    # 2. Проекция 16D шара Пуанкаре (poincare_bin + poincare_meta)
    p_meta = reader.read_json("poincare_meta")
    nodes_raw = p_meta if isinstance(p_meta, list) else p_meta.get("nodes", [])
    p_bytes = reader.read_bytes("poincare_bin")
    vecs = np.frombuffer(p_bytes, dtype=np.float32).reshape(len(nodes_raw), -1)

    # Выбираем первые 2 главные оси (или SVD-проекцию в 2D с сохранением радиуса Пуанкаре)
    u, s, vt = np.linalg.svd(vecs - vecs.mean(axis=0), full_matrices=False)
    proj_2d = vecs @ vt[:2].T
    radii = np.linalg.norm(vecs, axis=1)

    pts_sample = []
    step = max(1, len(nodes_raw) // 900)
    for i in range(0, len(nodes_raw), step):
        nd = nodes_raw[i]
        pts_sample.append({
            "id": nd.get("id", f"n_{i}"),
            "name": nd.get("name", ""),
            "type": nd.get("type", "Node"),
            "x": round(float(proj_2d[i, 0]), 4),
            "y": round(float(proj_2d[i, 1]), 4),
            "r": round(float(radii[i]), 4)
        })

    # 3. Фасциальные мосты и меридианы из zma_physics + выжившие тропические рёбра из tcb_tropical
    zma = reader.read_json("zma_physics")
    bridges = zma.get("bridges", [])

    tcb_raw = reader.read_bytes("tcb_tropical")
    # Читаем выборку конечных рёбер (< 1e6) из матрицы TCB3
    hdr_off = 16
    vals = np.frombuffer(tcb_raw[hdr_off:hdr_off + 618 * 618 * 4], dtype=np.float32)
    finite_mask = np.isfinite(vals) & (vals < 1e5) & (vals > 0)
    finite_cnt = int(np.sum(finite_mask))
    min_val = float(vals[finite_mask].min()) if finite_cnt > 0 else 0.0

    payload = {
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "toc": toc_list,
        "poincare_total": len(nodes_raw),
        "poincare_sample": pts_sample,
        "bridges": bridges,
        "tcb_finite_edges": finite_cnt,
        "tcb_min_weight": round(min_val, 4)
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>THHF-PHC v1.0 — Unified Organism Topology Explorer</title>
<style>
  body {{ margin: 0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; background: #0d1117; color: #c9d1d9; }}
  header {{ padding: 16px 24px; background: #161b22; border-bottom: 1px solid #30363d; display: flex; justify-content: space-between; align-items: center; }}
  h1 {{ margin: 0; font-size: 16px; color: #58a6ff; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 16px 24px; }}
  .card {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 16px; }}
  .card h2 {{ margin: 0 0 12px 0; font-size: 14px; color: #79c0ff; }}
  canvas {{ width: 100%; height: 420px; background: #090c10; border-radius: 6px; border: 1px solid #21262d; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid #21262d; }}
  th {{ color: #8b949e; }}
  .bar {{ height: 8px; background: #238636; border-radius: 4px; }}
  .stat {{ display: flex; gap: 20px; font-size: 13px; color: #8b949e; }}
  .stat b {{ color: #f0f6fc; }}
  #tooltip {{ position: fixed; pointer-events: none; background: #1f2428; border: 1px solid #58a6ff; padding: 6px 10px; border-radius: 4px; font-size: 12px; display: none; }}
</style>
</head>
<body>
<header>
  <h1>THHF-PHC v1.0 · Unified Binary Container Topology (thhf_organism.bin)</h1>
  <div class="stat">
    <span>Size: <b>{payload['total_mb']} MB</b></span>
    <span>Poincaré Nodes: <b>{payload['poincare_total']}</b></span>
    <span>Tropical Edges: <b>{payload['tcb_finite_edges']}</b> (min={payload['tcb_min_weight']})</span>
  </div>
</header>
<div class="grid">
  <div class="card">
    <h2>1. Poincaré Ball B^16 Geodesic Projection (SVD 2D + Radial Hierarchy)</h2>
    <canvas id="poincareCanvas" width="600" height="420"></canvas>
  </div>
  <div class="card">
    <h2>2. Fascial Meridian Couplings (Zc013 Surface / Deep Graph)</h2>
    <canvas id="meridianCanvas" width="600" height="420"></canvas>
  </div>
  <div class="card" style="grid-column: span 2;">
    <h2>3. Binary Container TOC & 64-Byte SIMD Memory Layout (thhf_organism.bin)</h2>
    <table id="tocTable">
      <thead><tr><th>Section</th><th>Offset (B)</th><th>Size (B)</th><th>Share</th><th>Visual Bar</th><th>SHA-256 Prefix</th></tr></thead>
      <tbody></tbody>
    </table>
  </div>
</div>
<div id="tooltip"></div>
<script>
const DATA = {json.dumps(payload, ensure_ascii=False)};

// 1. Render TOC Table
const tbody = document.querySelector("#tocTable tbody");
DATA.toc.forEach(s => {{
  const tr = document.createElement("tr");
  tr.innerHTML = `<td><b>${{s.name}}</b></td><td>${{s.offset}}</td><td>${{s.size.toLocaleString()}}</td><td>${{s.pct}}%</td>
    <td style="width:200px"><div class="bar" style="width:${{Math.max(2, s.pct * 2)}}%"></div></td><td><code>${{s.sha}}...</code></td>`;
  tbody.appendChild(tr);
}});

// 2. Render Poincaré Ball
const pCvs = document.getElementById("poincareCanvas");
const pCtx = pCvs.getContext("2d");
const cx = pCvs.width / 2, cy = pCvs.height / 2, R = 185;
pCtx.strokeStyle = "#30363d";
[0.25, 0.5, 0.75, 1.0].forEach(f => {{
  pCtx.beginPath(); pCtx.arc(cx, cy, R * f, 0, Math.PI * 2); pCtx.stroke();
}});

const colors = {{ "Acupoint": "#58a6ff", "Syndrome": "#f85149", "Herb": "#3fb950", "Formula": "#d29922" }};
const maxCoord = Math.max(...DATA.poincare_sample.map(p => Math.hypot(p.x, p.y)), 0.01);
const screenPts = DATA.poincare_sample.map(p => {{
  const sx = cx + (p.x / maxCoord) * R * 0.92;
  const sy = cy + (p.y / maxCoord) * R * 0.92;
  pCtx.fillStyle = colors[p.type] || "#8b949e";
  pCtx.beginPath(); pCtx.arc(sx, sy, p.type === "Acupoint" ? 2.6 : 2.0, 0, Math.PI * 2); pCtx.fill();
  return {{ ...p, sx, sy }};
}});

const tip = document.getElementById("tooltip");
pCvs.addEventListener("mousemove", e => {{
  const rect = pCvs.getBoundingClientRect();
  const mx = (e.clientX - rect.left) * (pCvs.width / rect.width);
  const my = (e.clientY - rect.top) * (pCvs.height / rect.height);
  const hit = screenPts.find(p => Math.hypot(p.sx - mx, p.sy - my) < 6);
  if (hit) {{
    tip.style.display = "block";
    tip.style.left = (e.clientX + 12) + "px";
    tip.style.top = (e.clientY + 12) + "px";
    tip.innerHTML = `<b>${{hit.name}}</b> (${{hit.type}})<br>r_B16 = ${{hit.r}}`;
  }} else {{
    tip.style.display = "none";
  }}
}});

// 3. Render 12-Meridian Circle & Fascial Bridges
const mCvs = document.getElementById("meridianCanvas");
const mCtx = mCvs.getContext("2d");
const mers = ["LU","LI","ST","SP","HT","SI","BL","KI","PC","TE","GB","LR"];
const mPos = {{}};
mers.forEach((m, idx) => {{
  const ang = (idx / 12) * Math.PI * 2 - Math.PI / 2;
  mPos[m] = {{ x: cx + Math.cos(ang) * 155, y: cy + Math.sin(ang) * 155 }};
}});

DATA.bridges.forEach(b => {{
  const p1 = mPos[b.from], p2 = mPos[b.to];
  if (!p1 || !p2) return;
  mCtx.strokeStyle = b.kind === "deep" ? "rgba(248, 81, 73, 0.55)" : "rgba(88, 166, 255, 0.55)";
  mCtx.lineWidth = b.kind === "deep" ? 2.0 : 1.3;
  mCtx.beginPath(); mCtx.moveTo(p1.x, p1.y); mCtx.lineTo(p2.x, p2.y); mCtx.stroke();
}});

mers.forEach(m => {{
  const p = mPos[m];
  mCtx.fillStyle = "#161b22"; mCtx.strokeStyle = "#58a6ff"; mCtx.lineWidth = 2;
  mCtx.beginPath(); mCtx.arc(p.x, p.y, 18, 0, Math.PI * 2); mCtx.fill(); mCtx.stroke();
  mCtx.fillStyle = "#f0f6fc"; mCtx.font = "bold 12px monospace"; mCtx.textAlign = "center"; mCtx.textBaseline = "middle";
  mCtx.fillText(m, p.x, p.y);
}});
</script>
</body>
</html>"""

    open(OUT_HTML, "w", encoding="utf-8").write(html)
    print(f"[TOPOLOGY VIEWER] Generated {OUT_HTML}")
    print(f"  • Container: {payload['total_mb']} MB ({len(toc_list)} sections)")
    print(f"  • Poincaré B^16: {payload['poincare_total']} nodes (sampled {len(pts_sample)} pts)")
    print(f"  • Fascial Bridges: {len(bridges)} couplings | TCB3 Finite Edges: {finite_cnt}")

if __name__ == "__main__":
    build_topology_html()
