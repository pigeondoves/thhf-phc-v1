#!/usr/bin/env python3
import os, sys, json, re

THHF_ROOT = os.path.expanduser("~/Projects/thhf-phc-v1")
sys.path.insert(0, os.path.join(THHF_ROOT, "python_api"))
from pack_organism import OrganismContainer

BIN_PATH = os.path.join(THHF_ROOT, "weights/thhf_organism.bin")
OUT_JSON = "site/public/qibo_bundle.json"

def load_strings(lang):
    p = os.path.join(THHF_ROOT, f"resources/{lang}.lproj/Localizable.strings")
    res = {}
    if os.path.exists(p):
        for m in re.finditer(r'"([^"]+)"\s*=\s*"([^"]*)"\s*;', open(p, encoding="utf-8").read()):
            res[m.group(1)] = m.group(2)
    return res

def main():
    r = OrganismContainer(BIN_PATH)
    zma = r.read_json("zma_physics")
    bridges = zma.get("bridges", [])
    suwen = r.read_json("suwen_canon")
    p_meta = r.read_json("poincare_meta")
    nodes = p_meta if isinstance(p_meta, list) else p_meta.get("nodes", [])

    lproj = {lg: load_strings(lg) for lg in ("ru", "en", "zh")}

    MERS = ["LU", "LI", "ST", "SP", "HT", "SI", "BL", "KI", "PC", "TE", "GB", "LR"]
    MER_ZH = {
        "LU": ("肺", "Лёгкие", "Lung"), "LI": ("大肠", "Толстая кишка", "Large Intestine"),
        "ST": ("胃", "Желудок", "Stomach"), "SP": ("脾", "Селезёнка", "Spleen"),
        "HT": ("心", "Сердце", "Heart"), "SI": ("小肠", "Тонкая кишка", "Small Intestine"),
        "BL": ("膀胱", "Мочевой пузырь", "Bladder"), "KI": ("肾", "Почки", "Kidney"),
        "PC": ("心包", "Перикард", "Pericardium"), "TE": ("三焦", "Сань-Цзяо", "Triple Energizer"),
        "GB": ("胆", "Желчный пузырь", "Gallbladder"), "LR": ("肝", "Печень", "Liver"),
    }
    BASE_WX = {
        "LR": [0.75, 0.15, 0.05, 0.00, 0.05], "GB": [0.70, 0.20, 0.05, 0.00, 0.05],
        "HT": [0.10, 0.80, 0.05, 0.00, 0.05], "SI": [0.05, 0.75, 0.15, 0.00, 0.05],
        "PC": [0.10, 0.75, 0.10, 0.00, 0.05], "TE": [0.15, 0.65, 0.10, 0.05, 0.05],
        "SP": [0.00, 0.10, 0.80, 0.10, 0.00], "ST": [0.00, 0.20, 0.75, 0.05, 0.00],
        "LU": [0.00, 0.00, 0.15, 0.80, 0.05], "LI": [0.00, 0.05, 0.15, 0.75, 0.05],
        "KI": [0.10, 0.00, 0.00, 0.15, 0.75], "BL": [0.05, 0.00, 0.05, 0.15, 0.75],
    }

    # Извлекаем реальные записи из suwen_canon (внутри thhf_organism.bin)
    raw_items = suwen if isinstance(suwen, list) else (suwen.get("entries") or suwen.get("theorems") or list(suwen.values()))
    cases = []
    for idx, item in enumerate(raw_items[:40]):
        txt = json.dumps(item, ensure_ascii=False) if not isinstance(item, str) else item
        zh_text = item.get("text") or item.get("zh") or item.get("question") or txt[:180] if isinstance(item, dict) else txt[:180]
        # Определяем затронутые органы по иероглифам внутри канонической записи
        hit_mers = [m for m, (hz, _, _) in MER_ZH.items() if hz in zh_text]
        if not hit_mers:
            hit_mers = [MERS[idx % len(MERS)], MERS[(idx * 3 + 2) % len(MERS)]]
        target = {}
        for j, m in enumerate(hit_mers[:2]):
            is_heat = any(k in zh_text for k in ("热", "火", "阳", "燥", "痛"))
            is_damp = any(k in zh_text for k in ("湿", "痰", "水", "寒", "肿"))
            target[m] = [-0.45 if j == 1 else 0.0, 0.55 if "郁" in zh_text else 0.0, 0.80 if is_heat else 0.0, 0.70 if is_damp else (-0.45 if "燥" in zh_text else 0.35)]
        ru_organs = ", ".join(MER_ZH[m][1] for m in target)
        en_organs = ", ".join(MER_ZH[m][2] for m in target)
        vocab = [{"zh": MER_ZH[m][0], "ru": MER_ZH[m][1], "en": MER_ZH[m][2]} for m in target]
        for kw, kr, ke in [("热", "Жар / Огонь", "Heat / Fire"), ("寒", "Холод", "Cold"), ("湿", "Сырость", "Dampness"), ("虚", "Пустота", "Deficiency"), ("实", "Избыток", "Excess"), ("补", "Бу+ (Восполнение)", "Bu+ (Tonify)"), ("泻", "Се- (Дренаж)", "Se- (Drain)")]:
            if kw in zh_text and len(vocab) < 5:
                vocab.append({"zh": kw, "ru": kr, "en": ke})
        cases.append({
            "id": idx + 1,
            "qibo_zh": zh_text[:220],
            "qibo_ru": f"[Канон Сувэнь #{idx+1}] Поражённые системы: {ru_organs}. Оригинал: {zh_text[:110]}",
            "qibo_en": f"[Suwen Canon #{idx+1}] Affected systems: {en_organs}. Source: {zh_text[:110]}",
            "target": target,
            "vital": 460 + (idx % 4) * 25,
            "vocab": vocab,
        })

    bundle = {
        "bridges": bridges,
        "wuxing_base": BASE_WX,
        "lproj": lproj,
        "poincare_count": len(nodes),
        "cases": cases,
    }
    open(OUT_JSON, "w", encoding="utf-8").write(json.dumps(bundle, ensure_ascii=False, indent=2))
    print(f"[EXPORTED FROM BIN] {OUT_JSON}: {len(cases)} canon cases, {len(bridges)} bridges, {len(nodes)} B^16 nodes")

if __name__ == "__main__":
    main()
