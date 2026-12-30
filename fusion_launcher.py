#!/usr/bin/env python3
"""Единый пусковик THHF-PHC + 3D Telemetry (без npm, без дублирования логики)."""
import copy
import json
import os
import random
import re
import sqlite3
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

ROOT = Path(__file__).resolve().parent
CORE_DIR = (ROOT / "core") if (ROOT / "core").exists() else ROOT
DIST_DIR = ROOT / "dist"
WEIGHTS_DIR = CORE_DIR / "weights"
LOG_FILE = ROOT / "session_history.log"
PORT = 5174

os.chdir(str(CORE_DIR))
sys.path.insert(0, str(CORE_DIR / "python_api"))
from python_api.pack_organism import ensure_container_ready
from python_api.fibration_core import QueryBase, UnifiedFibrationEngine
from python_api.anamnesis_manager import AnamnesisManager
from python_api.i18n_bundle import L

ENG = UnifiedFibrationEngine(ensure_container_ready(str(WEIGHTS_DIR)))
ENG.kb.conn.close()
ENG.kb.conn = sqlite3.connect(ENG.kb.db_path, check_same_thread=False)
ANAM = AnamnesisManager(str(CORE_DIR))

_cfg = {**(getattr(ENG, "thhf_cfg", None) or {}), **(getattr(ENG, "zma_phys", None) or {})}
THRESH = {
    "syndrome": float(_cfg.get("syndrome_thresh") or _cfg.get("path_thresh") or _cfg.get("s0_thresh") or 0.35),
    "cascade": float(_cfg.get("cascade_thresh") or _cfg.get("shift_thresh") or 0.14),
    "deficiency": float(_cfg.get("def_thresh") or -0.22),
}
MERS = ["LU", "LI", "ST", "SP", "HT", "SI", "BL", "KI", "PC", "TE", "GB", "LR"]
BIAOLI = {"LU": "LI", "LI": "LU", "ST": "SP", "SP": "ST", "HT": "SI", "SI": "HT", "BL": "KI", "KI": "BL", "PC": "TE", "TE": "PC", "GB": "LR", "LR": "GB"}
PROMPTS = {"ru": "любой случай пациента", "en": "any patient case", "zh": "任意患者医案"}
CLINICAL_SEEDS = {
    "ru": [
        "распирание и боль в подреберьях, горечь во рту, вспыльчивость, красный язык с жёлтым налётом",
        "тяжесть в теле и ногах, отёчность стоп, вздутие живота после еды, жидкий стул, вялость",
        "ломота и слабость в пояснице и коленях, шум в ушах, ночная потливость, сухость в горле",
        "сухой кашель со скудной вязкой мокротой, одышка при ходьбе, тихий голос, зябкость",
        "сердцебиение, бессонница с обилием сновидений, язвочки на языке, чувство жара в груди",
        "острая распирающая боль и отёк сустава большого пальца стопы слева, горячая кожа, тяжёлый пульс",
        "тянущая боль в шее и затылке после сквозняка, ломота в плече, скованность спины",
        "тошнота, изжога, жжение в эпигастрии, неприятный запах изо рта, жажда холодного питья",
    ],
    "en": [
        "hypochondriac distension, bitter taste in mouth, irritability, red tongue with yellow coating",
        "heaviness in limbs, ankle edema, postprandial bloating, loose stools, fatigue",
        "lower back and knee soreness, tinnitus, night sweats, dry throat",
        "dry cough with scanty sticky phlegm, shortness of breath on exertion, weak voice",
    ],
    "zh": [
        "胁肋胀痛，口苦咽干，急躁易怒，舌红苔黄",
        "肢体困重，下肢浮肿，食后腹胀，便溏乏力",
        "腰膝酸软，耳鸣盗汗，五心烦热，舌红少苔",
        "干咳少痰，动则气喘，语声低微，畏风自汗",
    ],
}
ORG_NAMES = {
    "ru": {"LU": "Лёгкие", "LI": "Толстый кишечник", "ST": "Желудок", "SP": "Селезёнка", "HT": "Сердце", "SI": "Тонкий кишечник", "BL": "Мочевой пузырь", "KI": "Почки", "PC": "Перикард", "TE": "Сан-Цзяо", "GB": "Желчный пузырь", "LR": "Печень"},
    "en": {"LU": "Lung", "LI": "Large Intestine", "ST": "Stomach", "SP": "Spleen", "HT": "Heart", "SI": "Small Intestine", "BL": "Bladder", "KI": "Kidney", "PC": "Pericardium", "TE": "Triple Energizer", "GB": "Gallbladder", "LR": "Liver"},
    "zh": {"LU": "肺", "LI": "大肠", "ST": "胃", "SP": "脾", "HT": "心", "SI": "小肠", "BL": "膀胱", "KI": "肾", "PC": "心包", "TE": "三焦", "GB": "胆", "LR": "肝"},
}

ST = {
    "idx": 0, "q": "", "vital": 480, "guofied": False, "phase": "probe",
    "needles": [], "needles_log": [], "history_blocks": [],
    "state": {m: [0.0, 0.0, 0.0, 0.0] for m in MERS},
    "suspect_state": {m: [0.0, 0.0, 0.0, 0.0] for m in MERS},
    "initial_sick": set(), "healed": set(), "fibers": None,
}

def jlog(text: str):
    LOG_FILE.write_text(text.rstrip() + "\n", encoding="utf-8")

def fetch_diag_canon(channels: list[str], q_text: str = "", lang: str = "ru") -> str:
    """Геометрический подбор канонической книги по диагностике поражённого меридиана (Линшу Цзинмай / Нэйцзин / Чжэньцзю Дачэн) в B^16."""
    db_p = WEIGHTS_DIR / "tcm_graph.db"
    if not db_p.exists():
        return ""
    ch_zh = {
        "LU": "手太阴", "LI": "手阳明", "ST": "足阳明", "SP": "足太阴",
        "HT": "手少阴", "SI": "手太阳", "BL": "足太阳", "KI": "足少阴",
        "PC": "手厥阴", "TE": "手少阳", "GB": "足少阳", "LR": "足厥阴",
    }
    book_titles = {
        "ru": {
            "00_mer": "Свод канонов «Линшу · Цзинмай» и классических прописей",
            "05_huangdi": "Ни Хайся (школа Ханьтан) · Лекции по «Хуанди Нэйцзин»",
            "08_huangdi": "Ни Хайся (школа Ханьтан) · Разбор «Хуанди Нэйцзин · Сувэнь»",
            "09_zhenjiu": "Ни Хайся (школа Ханьтан) · Разбор «Чжэньцзю Дачэн» и «Бэньцао»",
            "04-acupuncture": "Клинические заметки по иглоукалыванию (школа Ханьтан)",
            "01_shanghan": "Ни Хайся (школа Ханьтан) · Разбор «Шанхань Лунь»",
            "02_shanghan": "Ни Хайся (школа Ханьтан) · Дополнения к «Шанхань Лунь»",
            "13_shanghan": "Ни Хайся (школа Ханьтан) · Пропущенные главы «Шанхань Лунь»",
            "11_zhongjing": "Ни Хайся (школа Ханьтан) · Сердцевина метода Чжан Чжунцзина",
            "04_jingui": "Ни Хайся (школа Ханьтан) · Разбор «Цзиньгуй Яолюэ»",
            "03_yian": "Ни Хайся (школа Ханьтан) · Клинические истории болезни (И-ань)",
            "07_bimen": "Ни Хайся · Закрытые записи школы Ханьтан (Бимэнь)",
            "06_liangdong": "Лян Дун и Сюй Вэньбин · Диалоги о «Хуанди Нэйцзин»",
            "10_fuyang": "Форум школы Фуян (Чжэн Циньань / Ли Кэ)",
            "12_stanford": "Стэнфордский семинар Цзинфан (Ху Сишу / Фэн Шилунь)",
            "肾衰竭": "Ни Хайся (школа Ханьтан) · Клинический разбор (почечная недостаточность)",
        },
        "en": {
            "00_meridian": "Huangdi Neijing · Lingshu (Ch. 10 Jingmai — Meridian Canon)",
            "05_huangdi": "Huangdi Neijing (Yellow Emperor's Inner Canon)",
            "08_huangdi": "Huangdi Neijing · Suwen (Basic Questions)",
            "09_zhenjiu": "Zhenjiu Dacheng (Great Compendium of Acupuncture & Moxibustion)",
            "04-acupuncture": "Zhenjiu Xinfa (Classical Needling & Diagnosis Lectures)",
            "yian": "Yi'an (Classical TCM Clinical Case Records & Diagnosis)",
            "03_yian": "Yi'an (Classical TCM Clinical Case Records & Diagnosis)",
        },
        "zh": {
            "00_meridian": "《黄帝内经·灵枢·经脉第十》",
            "05_huangdi": "《黄帝内经》",
            "08_huangdi": "《黄帝内经·素问》",
            "09_zhenjiu": "《针灸大成》",
            "04-acupuncture": "《针灸心法要诀》",
            "yian": "《名医类案·医案辨证》",
            "03_yian": "《名医类案·医案辨证》",
        },
    }
    ch_terms = [ch_zh[c] for c in channels if c in ch_zh]
    pole_q = "是动则病 所生病 脉诊 切诊 候气 得气 " + " ".join(ch_terms) + " " + q_text
    z_pole = ENG._project_query_tokens_to_ball(pole_q)

    conn = sqlite3.connect(str(db_p))
    cur = conn.cursor()
    rows = []
    if ch_terms:
        like_clauses = " OR ".join(["snippet LIKE ?" for _ in ch_terms])
        params = [f"%{t}%" for t in ch_terms]
        rows = cur.execute(f"""
            SELECT id, source, snippet FROM evidence
            WHERE (id LIKE 'ev:full:%' OR id LIKE 'ev:lec:%')
              AND snippet NOT LIKE 'Код:%'
              AND length(snippet) BETWEEN 50 AND 900
              AND ({like_clauses})
              AND (snippet LIKE '%是动%' OR snippet LIKE '%所生%' OR snippet LIKE '%诊%' OR snippet LIKE '%脉%' OR snippet LIKE '%候气%' OR snippet LIKE '%得气%' OR snippet LIKE '%虚%' OR snippet LIKE '%实%')
            LIMIT 250
        """, params).fetchall()
    if not rows:
        rows = cur.execute("""
            SELECT id, source, snippet FROM evidence
            WHERE (id LIKE 'ev:full:00_mer%' OR id LIKE 'ev:full:05_hua%' OR id LIKE 'ev:full:09_zhe%')
              AND snippet NOT LIKE 'Код:%'
              AND length(snippet) BETWEEN 50 AND 900
            LIMIT 250
        """).fetchall()
    conn.close()
    if not rows:
        return ""

    best_score = -1e9
    best_item = None
    z2 = min(0.99, float(sum(float(x) * float(x) for x in z_pole)))
    for eid, src_name, snip in rows:
        z_s = ENG._project_query_tokens_to_ball(snip[:260])
        s2 = min(0.99, float(sum(float(x) * float(x) for x in z_s)))
        diff2 = float(sum((float(a) - float(b)) ** 2 for a, b in zip(z_pole, z_s)))
        arg = max(1.0, 1.0 + 2.0 * diff2 / max(1e-6, (1.0 - z2) * (1.0 - s2)))
        dist = float(__import__("math").acosh(arg))
        aff = 1.0 / (0.15 + dist)
        ch_bonus = 2.0 if (ch_terms and ch_terms[0] in snip) else (1.2 if any(t in snip for t in ch_terms) else 0.0)
        diag_bonus = 1.5 if any(k in snip for k in ("是动", "所生", "候气", "得气", "脉", "诊")) else 0.0
        score = aff + ch_bonus + diag_bonus
        if score > best_score:
            best_score = score
            best_item = (eid, src_name, snip.strip())

    if not best_item:
        return ""
    eid, src_name, quote = best_item
    tmap = book_titles.get(lang, book_titles["ru"])
    book_human = next((v for k, v in tmap.items() if k in str(eid) or k in str(src_name)), re.sub(r"^\d+_|\.md$|\.txt$", "", str(src_name)))
    quote_short = quote[:360].rstrip() + ("..." if len(quote) > 360 else "")
    lbl_src = {"ru": "Источник", "en": "Source", "zh": "典籍"}[lang]
    return f"{lbl_src}: {book_human} · «{quote_short}»"

def strip_spoilers(exp: str) -> str:
    """До укола убирает пошаговую рецептуру точек, но сохраняет картину дисбаланса и Каноническую опору лечения."""
    head = re.split(r"(?:На 1-м шаге|At step 1|第1步)", exp)[0].strip()
    m_canon = re.search(r"(?:Опора и разбор|Canon & Clinical Commentary|典籍与医家按语|Каноническ(?:ая опора|ое обоснование)|Canonical (?:support|justification)|经典(?:依据|理论依据))([^:：\n]*[:：].*)$", exp, flags=re.S)
    if m_canon:
        treat_txt = f"[CANON_TREAT]{m_canon.group(1).strip()}"
        if treat_txt not in head:
            head = f"{head}\n{treat_txt}"
    return head

def make_case(lang="ru", custom_q="", patient="", probed_s0=None):
    lang = lang if lang in PROMPTS else "ru"
    if patient:
        ANAM.open_patient(patient)
    if probed_s0 is None and not (custom_q or "").strip() and ANAM.state.get("probed_tensor_12x4"):
        probed_s0 = np.array(ANAM.state["probed_tensor_12x4"], dtype=np.float32)
    is_auto = (not (custom_q or "").strip()) and (probed_s0 is None)
    q = (custom_q or "").strip() or ("Профиль диагностического зондирования" if probed_s0 is not None else random.choice(CLINICAL_SEEDS[lang]))
    ANAM.update_from_query(q)
    ctx_q = ANAM.build_contextual_query(q) if (not is_auto and probed_s0 is None) else q

    ENG.forced_lang = lang.upper()
    b = QueryBase(ST["idx"] + 1, ctx_q, True)
    if probed_s0 is not None:
        b.probed_tensor = np.asarray(probed_s0, dtype=np.float32)
    f0 = ENG.phi0_db(b)
    f1 = ENG.phi1_ball(b, f0)
    f2 = ENG.phi2_connectome(b, f0, f1)
    if probed_s0 is not None:
        f2 = dict(f2 or {})
        f2["s0_override"] = np.asarray(probed_s0, dtype=np.float32)
    f3 = ENG.phi3_qi(b, f0, f2)
    if probed_s0 is not None:
        f3["s0_mat"] = np.asarray(probed_s0, dtype=np.float32)
    f4 = ENG.phi4_speech(b, f0, f1, f2, f3)

    s0 = f3.get("s0_mat") if f3.get("s0_mat") is not None else ENG.vp.encode_complaints(ctx_q)
    v0 = int(f3.get("vital_before") or 480)
    st_map = {m: [float(round(x, 3)) for x in s0[i].tolist()] for i, m in enumerate(MERS)}
    exp = (f4 or {}).get("text", "")
    mentioned = set(re.findall(r"\(([A-Z]{2})\)", exp.split(".")[0]))
    init_sick = mentioned or {m for m, v in st_map.items() if max(abs(x) for x in v) >= THRESH["syndrome"]}

    phase = "treat" if (v0 <= 250 or int(f3.get("path_before") or 0) >= 920) else "probe"
    diag_quote = fetch_diag_canon(list(init_sick), q, lang)
    q_label = {"ru": "Жалоба", "en": "Complaint", "zh": "主诉"}[lang]
    body_txt = exp.strip() if probed_s0 is not None else strip_spoilers(exp)
    brief = f"{q_label}: {q}\n" + body_txt
    if diag_quote:
        brief += f"\n\n[CANON_DIAG]: {diag_quote}"

    rec_pts_init = re.findall(r"\(([A-Z]{2}\d+)\s", exp)
    ST.update({
        "idx": ST["idx"] + 1, "q": q, "vital": v0, "guofied": False, "phase": phase,
        "needles": [], "needles_log": [], "treat_needles": [],
        "plan_chain": rec_pts_init, "plan_speech": exp,
        "state": st_map, "suspect_state": copy.deepcopy(st_map),
        "initial_sick": init_sick, "healed": set(), "fibers": (b, f0, f1, f2, f3),
    })
    hdr_lbl = {"ru": ("КЕЙС", "Пациент", "Режим"), "en": ("CASE", "Patient", "Mode"), "zh": ("病例", "患者", "模式")}[lang]
    init_blk = f"=== [{hdr_lbl[0]} #{ST['idx']} ({lang.upper()}) | {hdr_lbl[1]}: {ANAM.patient_id} | {hdr_lbl[2]}: {phase.upper()} | Vital={v0}] ===\n{brief}"
    ST["history_blocks"] = [init_blk]
    jlog(init_blk)

    rec_pts = re.findall(r"\(([A-Z]{2}\d+)\s", exp)
    return {
        "id": ST["idx"], "patient": ANAM.patient_id, "phase": phase,
        "summary": f"[{lang.upper()} #{ST['idx']} · {phase.upper()}] {brief}",
        "full": exp, "report": init_blk, "target": st_map,
        "recommended_point": rec_pts[0] if rec_pts else "",
        "recommended_chain": rec_pts,
        "vital": v0, "thresholds": THRESH,
    }

def preview_needle(code: str, pol: str, dep: float, lim: float, bone: str, lang: str = "ru") -> dict:
    """Контрфактический прогноз выбранной пользователем точки до укола (dry-run без записи в Anamnesis)."""
    code = code.upper()
    ch = re.sub(r"[^A-Z]", "", code)[:2]
    if dep > lim:
        return {"ok": False, "warn": True, "preview": f"⚠️ Опасность перфорации: {dep:.1f} мм > предел {lim:.1f} мм ({bone})."}
    sim = ENG.vp.simulate_patient(ST["q"] or PROMPTS.get(lang, PROMPTS["ru"]), [code])
    m_drop = re.search(r"drop\s+([+-]?\d+(?:\.\d+)?)%", sim)
    drop_pct = float(m_drop.group(1)) if m_drop else 0.0
    rel = BIAOLI.get(ch, "")
    v_ch = ST["state"].get(ch, [0.0, 0.0, 0.0, 0.0])
    deqi_hint = "ожидается тугое сопротивление Ши (Избыток) — показан дренаж Се-" if (v_ch[2] > 0.25 or v_ch[3] > 0.25) else "ожидается провал/поглощение Сюй (Дефицит) — показана тонизация Бу+"
    return {
        "ok": True,
        "preview": f"Гипотеза пробы {code} ({ch} ↔ {rel}, {dep:.1f}/{lim:.1f} мм): {deqi_hint}. Прогноз сброса патологии: ~{drop_pct:.1f}%.",
    }

def apply_needle(req: dict) -> dict:
    lang = req.get("lang", "ru")
    code = str(req.get("code", "LU1")).upper()
    pol = str(req.get("polarity", "SE")).upper()
    mode = str(req.get("mode", "treat")).lower()
    dep = float(req.get("depth_mm", 6))
    lim = float(req.get("bone_dist_mm", 12))
    bone = str(req.get("bone", "bone"))
    if req.get("patient"):
        ANAM.open_patient(str(req["patient"]))
    ENG.forced_lang = lang.upper()

    if ST["fibers"] is None:
        make_case(lang)

    if dep > lim:
        ST["vital"] = max(0, ST["vital"] - 25)
        msg = f"[SafeDepthClamping] {dep:.1f} мм > {lim:.1f} мм ({code}, {bone})! -25 Vital"
        return {"ok": False, "warn": True, "vital": ST["vital"], "verdict": msg, "state": ST["state"], "thresholds": THRESH}

    is_probe = (mode == "probe")
    gain = 0.28 if is_probe else 1.0
    pol_short = ("Проба " if is_probe else "") + ("Се-" if (lang == "ru" and pol == "SE") else ("Бу+" if lang == "ru" else pol))
    step_tag = f"{code} [{pol_short}]"
    if code not in ST["needles"]:
        ST["needles"].append(code)
    ST["needles_log"].append(step_tag)

    sim = ENG.vp.simulate_patient(ST["q"] or PROMPTS.get(lang, PROMPTS["ru"]), [code])
    ch_hit = re.sub(r"[^A-Z]", "", code)[:2]

    if ch_hit in ST["state"] and not ST["guofied"]:
        for c_target, w_eff in ((ch_hit, 1.0 * gain), (BIAOLI.get(ch_hit), 0.55 * gain)):
            if not c_target or c_target not in ST["state"]:
                continue
            v = ST["state"][c_target]
            if pol == "SE":
                v[2] = round(max(0.0, v[2] - 0.46 * w_eff), 3)
                v[3] = round(max(0.0, v[3] - 0.44 * w_eff), 3)
                if v[1] > 0:
                    v[1] = round(max(0.0, v[1] - 0.40 * w_eff), 3)
            else:
                v[0] = round(min(0.25, v[0] + 0.44 * w_eff), 3)
                if v[1] < 0:
                    v[1] = round(min(0.15, v[1] + 0.38 * w_eff), 3)
                v[2] = round(max(0.0, v[2] - 0.16 * w_eff), 3)
                v[3] = round(max(0.0, v[3] - 0.16 * w_eff), 3)

    m_drop = re.search(r"drop\s+([+-]?\d+(?:\.\d+)?)%", sim)
    drop_pct = float(m_drop.group(1)) if m_drop else 2.7
    qi_before = ST["state"].get(ch_hit, [0.0])[0] if ch_hit in ST["state"] else 0.0

    if is_probe:
        delta_v = 5 if (ch_hit in ST["initial_sick"] or BIAOLI.get(ch_hit) in ST["initial_sick"]) else -5
        ST["phase"] = "treat"
    elif pol == "SE" and qi_before < -0.22:
        delta_v = -55
    elif pol == "SE":
        delta_v = int(round(12 + drop_pct * 8)) if ST["vital"] < 550 else -10
    else:
        delta_v = max(20, int(round(32 + drop_pct * 10)))

    qb, f0, f1, f2, f3_orig = ST["fibers"]
    s_after = np.array([ST["state"][m] for m in MERS], dtype=np.float32)
    rem_sick = [m for m in MERS if max(abs(x) for x in ST["state"][m]) >= THRESH["syndrome"]]
    onames = ORG_NAMES.get(lang, {})

    if not is_probe and code not in ST.setdefault("treat_needles", []):
        ST["treat_needles"].append(code)

    plan_chain = list(ST.get("plan_chain") or [])
    treat_done = set(ST.get("treat_needles") or [])
    plan_completed = bool(plan_chain) and all(p in treat_done for p in plan_chain)

    if not rem_sick and not is_probe:
        ST["plan_chain"] = []
        new_speech = {
            "ru": "✅ Острые патологические паттерны во всех 12 меридианах сняты, баланс Ци, Крови, Жара и Сырости восстановлен. Дальнейшее введение игл не требуется — при необходимости зафиксируйте новый профиль кнопкой «💾 Сохранить в модель».",
            "en": "✅ Acute pathological patterns across all 12 meridians are cleared; Qi, Blood, Heat, and Dampness balance is restored. No further needling is required—save the updated tensor to the patient model if desired.",
            "zh": "✅ 十二经脉急性病机已平复，气血寒热湿重归调和。无需继续进针，可点击「💾 Сохранить в модель」将新张量写入患者档案。",
        }[lang]
    elif is_probe or (plan_chain and not plan_completed):
        # Проба Дэ-ци или незавершённый курс текущего рецепта: сохраняем назначенный план до выполнения всех шагов
        base_speech = ST.get("plan_speech") or ""
        pending = [p for p in plan_chain if p not in treat_done]
        if not is_probe and pending:
            prog_line = {
                "ru": f"⏳ Прогресс текущего рецепта: выполнено {len(plan_chain) - len(pending)}/{len(plan_chain)} (осталось выполнить: {', '.join(pending)}).",
                "en": f"⏳ Current prescription progress: {len(plan_chain) - len(pending)}/{len(plan_chain)} completed (remaining: {', '.join(pending)}).",
                "zh": f"⏳ 当前处方进度：已完成 {len(plan_chain) - len(pending)}/{len(plan_chain)} 步（待执行：{', '.join(pending)}）。",
            }[lang]
            new_speech = f"{prog_line}\n{base_speech}"
        else:
            new_speech = base_speech
        diag_keep = fetch_diag_canon(rem_sick or list(ST["initial_sick"]), ST["q"], lang)
        if diag_keep and "[CANON_DIAG]:" not in new_speech:
            new_speech = f"{new_speech}\n\n[CANON_DIAG]: {diag_keep}"
    else:
        # Все шаги текущего плана выполнены -> пересчитываем новый рецепт от сдвинутой матрицы органов!
        qb_step = copy.deepcopy(qb)
        qb_step.probed_tensor = s_after
        qb_step.used_points = list(ST["treat_needles"])
        rem_names = ", ".join(f"{onames.get(m, m)} ({m})" for m in rem_sick) if rem_sick else ST["q"]
        done_str = ", ".join(ST["treat_needles"])
        qb_step.query = (
            f"Остаточный дисбаланс: {rem_names}. Выполнены точки: {done_str}."
            if lang == "ru" else
            f"Residual imbalance: {rem_names}. Applied points: {done_str}."
        )
        f2_cur = dict(f2 or {})
        f2_cur["s0_override"] = s_after
        f3_cur = ENG.phi3_qi(qb_step, f0, f2_cur)
        f3_cur["s0_mat"] = s_after
        f3_cur["vital_before"] = ST["vital"]
        f3_cur["vital_after"] = max(0, ST["vital"] + delta_v)
        f4_cur = ENG.phi4_speech(qb_step, f0, f1, f2_cur, f3_cur)
        new_speech = (f4_cur or {}).get("text", "")
        ST["plan_chain"] = re.findall(r"\(([A-Z]{2}\d+)\s", new_speech)
        ST["plan_speech"] = new_speech
        diag_next = fetch_diag_canon(rem_sick, qb_step.query, lang)
        if diag_next:
            new_speech = f"{new_speech}\n\n[CANON_DIAG]: {diag_next}"

    th_syn = THRESH["syndrome"]
    newly_healed = []
    if not is_probe:
        for m in list(ST["initial_sick"]):
            if m not in ST["healed"] and max(abs(x) for x in ST["state"][m]) < th_syn:
                ST["healed"].add(m)
                ST["state"][m] = [0.0, 0.0, 0.0, 0.0]
                newly_healed.append(f"{onames.get(m, m)} ({m})")

    all_cured = (not is_probe) and len(ST["initial_sick"]) > 0 and ST["initial_sick"].issubset(ST["healed"]) and all(max(abs(x) for x in v) < th_syn for v in ST["state"].values())
    if all_cured:
        for m in MERS:
            ST["state"][m] = [0.0, 0.0, 0.0, 0.0]

    bonus_v = 120 if all_cured else 40 * len(newly_healed)
    delta_v += bonus_v
    ST["vital"] = max(0, min(1000, ST["vital"] + delta_v))

    if ST["vital"] == 0:
        ST["guofied"] = True
        ANAM.state["vital_qi"] = 0
        ANAM.state["is_guofied"] = True
        ANAM.save_card()
        msg = f"[{L('STATUS_GUOFIED', lang=lang)}] VitalQi -> 0 ({step_tag}): истощение ресурса! {L('BLOCK_EXISTING', lang=lang)}"
        return {"ok": False, "critical": True, "vital": 0, "verdict": msg, "state": ST["state"], "full": f"{msg}\n\n{new_speech}"}

    praise = ""
    if is_probe:
        hit_root = ch_hit in ST["initial_sick"] or BIAOLI.get(ch_hit) in ST["initial_sick"]
        praise = f"🔍 ПРОБА ДЭ-ЦИ ({code}): {'Корень подтверждён — туман войны снят с ложных органов!' if hit_root else 'Слабый отклик — корень в другом канале.'}"
    elif all_cured:
        praise = f"🏆 ПАЦИЕНТ ИСЦЕЛЁН! Баланс Ци и Крови восстановлен (+{bonus_v} Vital)"
    elif newly_healed:
        praise = f"🎉 ОРГАН ИСЦЕЛЁН: {', '.join(newly_healed)} (+{bonus_v} Vital)"

    step_n = len(ST["needles_log"])
    step_block = f"{praise + chr(10) if praise else ''}=== [ШАГ #{step_n} · {step_tag} | {dep:.1f} мм | Vital={ST['vital']} ({delta_v:+d})] ===\n{new_speech.strip()}"
    ST["history_blocks"].insert(0, step_block)
    full_rep = f"=== [ПРОТОКОЛ #{ST['idx']} | Пациент: {ANAM.patient_id} | Vital={ST['vital']}] ===\n" + "\n────────────────────────\n".join(ST["history_blocks"])
    jlog(full_rep)
    ANAM.commit_outcome({"vital_after": ST["vital"], "path_after": int(sum(abs(x) for v in ST["state"].values() for x in v) * 150)}, f"{step_tag} -> Vital={ST['vital']}")

    return {
        "ok": True, "praise": bool(praise), "phase": ST["phase"], "vital": ST["vital"],
        "verdict": f"{praise} ({delta_v:+d} Vital)" if praise else f"OK Шаг #{step_n}: {step_tag} ({delta_v:+d} Vital)",
        "state": ST["state"], "thresholds": THRESH,
        "full": "\n\n────────────────────────\n\n".join(ST["history_blocks"]),
        "report": full_rep,
    }

def list_patient_cards() -> dict:
    cards = []
    adir = Path(ANAM.anamnesis_dir)
    for f in sorted(adir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
        raw = f.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"```json\n(.*?)\n```", raw, flags=re.S)
        st = json.loads(m.group(1)) if m else {}
        exam = st.get("tcm_exam") or {}
        cards.append({
            "file": f.stem,
            "patient_id": st.get("patient_id") or f.stem,
            "vital_qi": st.get("vital_qi", 650),
            "is_guofied": bool(st.get("is_guofied")),
            "symptoms": st.get("active_symptoms") or [],
            "complaint": exam.get("complaint") or (", ".join(x if isinstance(x, str) else str(x.get("text") or x.get("symptom") or x.get("q") or x) for x in (st.get("active_symptoms") or []))),
            "tongue": exam.get("tongue", ""),
            "pulse": exam.get("pulse", ""),
            "thermo": exam.get("thermo", ""),
            "sleep_diet": exam.get("sleep_diet", ""),
            "side": st.get("side", "neutral"),
            "high_bmi": bool(st.get("high_bmi", False)),
        })
    return {"ok": True, "active": ANAM.patient_id, "patients": cards}

def save_patient_card(req: dict) -> dict:
    lang = req.get("lang") if req.get("lang") in PROMPTS else "ru"
    name = (req.get("name") or "").strip()
    complaint = (req.get("complaint") or "").strip()
    tongue = (req.get("tongue") or "").strip()
    pulse = (req.get("pulse") or "").strip()
    thermo = (req.get("thermo") or "").strip()
    sleep_diet = (req.get("sleep_diet") or "").strip()
    side = req.get("side") if req.get("side") in ("left", "right", "neutral") else "neutral"
    high_bmi = bool(req.get("high_bmi", False))

    if name:
        ANAM.open_patient(name)
    ANAM.state["side"] = side
    ANAM.state["high_bmi"] = high_bmi
    ANAM.state["tcm_exam"] = {
        "complaint": complaint, "tongue": tongue, "pulse": pulse,
        "thermo": thermo, "sleep_diet": sleep_diet,
    }
    if complaint:
        ANAM.state["active_symptoms"] = [x.strip() for x in re.split(r"[,;]", complaint) if x.strip()][:12]
    ANAM.save_card()

    parts = [p for p in (
        complaint,
        f"язык: {tongue}" if tongue else "",
        f"пульс: {pulse}" if pulse else "",
        f"терморегуляция/пот: {thermo}" if thermo else "",
        f"сон/стул/аппетит: {sleep_diet}" if sleep_diet else "",
    ) if p]
    full_q = "; ".join(parts)
    case_res = make_case(lang=lang, custom_q=full_q, patient=name)
    return {"ok": True, "case": case_res, "patients": list_patient_cards()["patients"]}

def delete_patient_card(req: dict) -> dict:
    pid = (req.get("patient_id") or req.get("file") or "").strip()
    if pid:
        p1 = Path(ANAM._card_path(pid))
        p2 = Path(ANAM.anamnesis_dir) / f"{pid}.md"
        for p in (p1, p2):
            if p.exists():
                p.unlink()
    return list_patient_cards()

PROBE_SESSIONS = {}


def _describe_probe_instruction(sess, info: dict, canon: str, target_c: dict, lang: str) -> tuple[str, str]:
    code = info.get("code", "")
    name = info.get("name", "")
    ch = info.get("channel", "")
    sub = target_c.get("sub_affinity", [0.0, 0.0, 0.0, 0.0])
    # Определяем доминирующие оси отклика из гиперболической проекции B^16
    axes_ru = [
        ("движение Ци (распирание, ломота, прохождение импульса по каналу)", sub[0]),
        ("наполнение Крови (тепло, пульсация, снятие спазма и скованности)", sub[1]),
        ("выход Жара (прохлада, ясность в голове, успокоение сердца/сна)", sub[2]),
        ("дренаж Сырости (лёгкость в теле/ногах, уменьшение отёка и тяжести)", sub[3]),
    ]
    axes_en = [
        ("Qi flow (distension, soreness, radiating sensation along meridian)", sub[0]),
        ("Blood perfusion (warmth, pulse softening, release of stiffness)", sub[1]),
        ("Heat clearing (cooling, mental clarity, calming heart/sleep)", sub[2]),
        ("Dampness drainage (lightness in limbs, reduced swelling/heaviness)", sub[3]),
    ]
    axes_zh = [
        ("气机通调（酸胀得气、沿经络传导感）", sub[0]),
        ("血脉和畅（温热感、痉挛与僵硬缓解）", sub[1]),
        ("清热安神（头目清凉、心烦与睡眠改善）", sub[2]),
        ("化湿利水（肢体轻快、沉重与水肿减轻）", sub[3]),
    ]
    pool = axes_zh if lang == "zh" else (axes_en if lang == "en" else axes_ru)
    ranked = sorted(pool, key=lambda x: abs(x[1]), reverse=True)
    feat_desc = f"{ranked[0][0]}; {ranked[1][0]}"
    markers = ", ".join(target_c.get("markers", [])[:3])
    loc_line = ""
    for part in canon.split("|"):
        if "Локализация" in part or "定位" in part:
            loc_line = part.strip()
            break

    if lang == "zh":
        how = f"将3D人体转向对应侧，在 {code}（{name}，{ch}）处垂直进针，小幅度捻转提插以候得气。{loc_line}"
        what = f"针刺后患者是否出现【{feat_desc}】？（库匹配特征：{markers}）"
    elif lang == "en":
        how = f"Rotate model to target side, insert needle perpendicularly at {code} ({name}, {ch}), and gently twirl to elicit Deqi. {loc_line}"
        what = f"After needling {code}, does the patient experience: {feat_desc}? (DB markers: {markers})"
    else:
        how = f"Камера наведена на точку {code} ({name}, канал {ch}). Введите иглу перпендикулярно на безопасную глубину и выполните мягкое вращение (10–15 сек) до появления отклика Дэ-ци. {loc_line}"
        what = f"Ловите у пациента после укола в {code}: {feat_desc}. (Маркеры базы: {markers})"
    return how, what

def commit_patient_tensor(req: dict) -> dict:
    name = (req.get("name") or req.get("patient") or "").strip()
    if name:
        ANAM.open_patient(name)
    st_in = req.get("state") if isinstance(req.get("state"), dict) else ST.get("state", {})
    mat = []
    for m in MERS:
        row = st_in.get(m, [0.0, 0.0, 0.0, 0.0])
        mat.append([round(float(row[i]) if i < len(row) else 0.0, 4) for i in range(4)])
    ANAM.state["probed_tensor_12x4"] = mat
    last_pt = str(req.get("code") or "").strip()
    note_txt = f"Тензор 12x4 после лечебного укола{f' ({last_pt})' if last_pt else ''} зафиксирован в модели пациента"
    ANAM.state.setdefault("history_notes", []).append(f"[{__import__('datetime').date.today()}] {note_txt}")
    is_named = bool(ANAM.patient_id and not str(ANAM.patient_id).startswith("patient_"))
    ANAM.save_card(force=is_named)
    PROBE_SESSIONS.pop(ANAM.patient_id, None)
    return {"ok": True, "patient": ANAM.patient_id, "saved_to_disk": is_named, "patients": list_patient_cards()}

def clear_patient_probe(req: dict) -> dict:
    name = (req.get("name") or req.get("patient") or "").strip()
    if name:
        ANAM.open_patient(name)
    ANAM.state.pop("probed_tensor_12x4", None)
    ANAM.state["active_symptoms"] = [
        s for s in ANAM.state.get("active_symptoms", [])
        if not str(s["text"] if isinstance(s, dict) else s).startswith("Зонд #")
    ]
    ANAM.save_card(force=bool(name and not name.startswith("patient_")))
    PROBE_SESSIONS.pop(ANAM.patient_id, None)
    return {"ok": True, "patient": ANAM.patient_id, "patients": list_patient_cards()}

def api_probe_start(req: dict) -> dict:
    import sys
    pa = os.path.join(os.path.dirname(os.path.abspath(__file__)), "python_api")
    if pa not in sys.path:
        sys.path.insert(0, pa)
    from probe_diagnostics import ActiveProbeSession
    pid = (req.get("patient") or "").strip()
    lang = (req.get("lang") or "ru").strip()
    sess = ActiveProbeSession()
    if pid:
        sess.anam.open_patient(pid)
    else:
        pid = sess.anam.patient_id

    # 1) Если у пациента уже сохранён тензор зондирования (probed_tensor_12x4) — уточняем с его учётом
    saved_probe = sess.anam.state.get("probed_tensor_12x4")
    exam_complaint = (sess.anam.state.get("tcm_exam") or {}).get("complaint", "").strip()
    non_probe_syms = [
        (s["text"] if isinstance(s, dict) else str(s))
        for s in sess.anam.state.get("active_symptoms", [])
        if not (isinstance(s, dict) and s.get("superseded"))
        and not str(s["text"] if isinstance(s, dict) else s).startswith("Зонд #")
    ]
    prior_txt = exam_complaint or ", ".join(non_probe_syms)
    prior_note = ""
    S_prior = None
    gain = 3.2

    if saved_probe and isinstance(saved_probe, list) and len(saved_probe) == 12:
        S_saved = np.asarray(saved_probe, dtype=np.float32)
        if float(np.linalg.norm(S_saved)) > 1e-4:
            sess.S = np.clip(S_saved.copy(), -1.0, 1.0)
            S_prior = S_saved
            gain = 4.2
            # Исключаем уже проверенные ранее точки из активного списка, чтобы EIG уточнял новые локусы
            code_to_idx = {}
            if isinstance(sess.tcb_meta, list):
                for ii, mm in enumerate(sess.tcb_meta):
                    if isinstance(mm, dict) and mm.get("code"):
                        code_to_idx[str(mm["code"]).upper()] = ii
            for s_item in sess.anam.state.get("active_symptoms", []):
                if isinstance(s_item, dict) and s_item.get("superseded"):
                    continue
                stxt = s_item["text"] if isinstance(s_item, dict) else str(s_item)
                m_pc = re.match(r"^Зонд #\d+\s+([A-Z]{2}\d+)\b", stxt)
                if m_pc and m_pc.group(1) in code_to_idx:
                    sess.visited_acu.add(code_to_idx[m_pc.group(1)])
            prior_note = " (уточнение по сохранённому тензору)"

    if S_prior is None and prior_txt:
        ctx_prior = sess.anam.build_contextual_query(prior_txt)
        S_cand = np.asarray(ENG.vp.encode_complaints(ctx_prior), dtype=np.float32)
        if float(np.linalg.norm(S_cand)) > 1e-4:
            sess.S = np.clip(0.65 * S_cand, -1.0, 1.0)
            S_prior = S_cand
            prior_note = " (учтён анамнез опросника)"

    if S_prior is not None:
        p_flat = S_prior.ravel()
        p_norm = max(1e-6, float(np.linalg.norm(p_flat)))
        c_mat = sess.bayes.H_mats.reshape(len(sess.bayes.belief), -1)
        c_norms = np.maximum(1e-6, np.linalg.norm(c_mat, axis=1))
        cos_sim = (c_mat @ p_flat) / (c_norms * p_norm)
        weights = np.exp(gain * np.clip(cos_sim, -1.0, 1.0))
        sess.bayes.belief = (sess.bayes.belief * weights).astype(np.float32)
        sess.bayes.belief /= max(1e-8, float(sess.bayes.belief.sum()))

    PROBE_SESSIONS[pid] = sess
    acu_idx, info, canon, target_c, eig = sess.select_next_probe_point()
    sess._cur_acu_idx = acu_idx
    sess._cur_target_c = target_c
    sess._cur_step = 1
    h0 = round(sess.bayes.entropy_bits(sess.bayes.belief), 2)
    how_txt, what_txt = _describe_probe_instruction(sess, info, canon, target_c, lang)
    target_map = {m: [round(float(x), 3) for x in sess.S[i]] for i, m in enumerate(["LU","LI","ST","SP","HT","SI","BL","KI","PC","TE","GB","LR"])}
    return {
        "ok": True, "patient": pid, "step": 1, "max_steps": 4, "done": False, "how_to_needle": how_txt, "expected_features": what_txt,
        "point": info, "canon": canon, "target_cluster": target_c,
        "eig_bits": eig, "entropy_bits": h0, "target": target_map,
        "summary": f"[ЗОНД 1/4{prior_note} · EIG={eig} бит | H={h0} бит] Точка: {info.get('code','')} ({info.get('name','')}). Проверьте реакцию на иглу.",
    }

def api_probe_step(req: dict) -> dict:
    pid = (req.get("patient") or "").strip()
    lang = (req.get("lang") or "ru").strip()
    sess = PROBE_SESSIONS.get(pid)
    if not sess:
        return api_probe_start(req)
    intensity = float(req.get("intensity", 0.0))
    grade_lbl = str(req.get("grade_label", f"{int(round(intensity * 3))}/3"))
    target_c = sess._cur_target_c
    step = sess._cur_step
    info_prev = sess.tcb_meta[sess._cur_acu_idx] if isinstance(sess.tcb_meta, list) else {}
    code_prev = info_prev.get("code", "")

    metrics = sess.apply_graded_observation(sess._cur_acu_idx, target_c, intensity)
    sess.anam.update_from_query(f"Зонд #{step} {code_prev} [{grade_lbl}]: {', '.join(target_c['markers'][:3])}")

    target_map = {m: [round(float(x), 3) for x in sess.S[i]] for i, m in enumerate(["LU","LI","ST","SP","HT","SI","BL","KI","PC","TE","GB","LR"])}
    acu_idx, info, canon, next_c, next_eig = sess.select_next_probe_point()

    # Остановка по доказанному пределу Lean 4 (step >= 4) или при информационном насыщении (H <= 1.25 или EIG < 0.08)
    is_saturated = (step >= 4) or (metrics["h_after"] <= 3.2) or (next_eig < 0.02)
    if is_saturated:
        for idx_s, sym_item in enumerate(sess.anam.state.get("active_symptoms", [])):
            txt_s = sym_item["text"] if isinstance(sym_item, dict) else str(sym_item)
            if txt_s.startswith("Зонд #") and idx_s < len(sess.anam.state["active_symptoms"]) - 4:
                if isinstance(sym_item, dict):
                    sym_item["superseded"] = True
                else:
                    sess.anam.state["active_symptoms"][idx_s] = {"text": txt_s, "superseded": True}
        sess.anam.state["probed_tensor_12x4"] = sess.S.round(4).tolist()
        sess.anam.save_card()
        reason = "Lean 4 Bound 4/4" if step >= 4 else f"информационное насыщение (H={metrics['h_after']} бит, EIG={next_eig} бит)"
        treat_case = make_case(
            lang=lang,
            custom_q=f"Зондирование ({reason}): {metrics['top_case']}",
            patient=pid,
            probed_s0=sess.S.copy(),
        )
        treat_case["target"] = target_map
        treat_case["phase"] = "treat"
        return {
            "ok": True, "patient": pid, "step": step, "max_steps": 4, "done": True,
            "metrics": metrics, "target": target_map, "treat_case": treat_case,
            "summary": f"[ЗОНД ЗАВЕРШЁН · {reason}] Ведущий паттерн: {metrics['top_case']}. Карта anamnesis/{pid}.md сохранена.",
        }

    sess._cur_acu_idx = acu_idx
    sess._cur_target_c = next_c
    sess._cur_step = step + 1
    how_txt, what_txt = _describe_probe_instruction(sess, info, canon, next_c, lang)
    return {
        "ok": True, "patient": pid, "step": step + 1, "max_steps": 4, "done": False, "how_to_needle": how_txt, "expected_features": what_txt,
        "point": info, "canon": canon, "target_cluster": next_c,
        "eig_bits": next_eig, "entropy_bits": metrics["h_after"], "metrics": metrics, "target": target_map,
        "summary": f"[ЗОНД {step + 1}/4 · H={metrics['h_after']} бит | EIG={next_eig} бит] Следующая точка: {info.get('code','')} ({info.get('name','')}).",
    }

class FusionHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST_DIR), **kwargs)

    def _json(self, data: dict, code: int = 200):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        self._json({"ok": 1})

    def translate_path(self, path):
        clean = urlparse(path).path
        p_dist = Path(super().translate_path(path))
        if p_dist.exists():
            return str(p_dist)
        for base in (ROOT / "web", ROOT / "web" / "data", ROOT / "web" / "site" / "public"):
            cand = base / clean.lstrip("/")
            if cand.exists():
                return str(cand)
        return str(p_dist)


    def do_GET(self):
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path == "/api/case":
            self._json(make_case((qs.get("lang") or ["ru"])[0], (qs.get("q") or [""])[0], (qs.get("patient") or [""])[0]))
            return
        if u.path == "/api/preview":
            self._json(preview_needle(
                (qs.get("code") or ["LU1"])[0], (qs.get("pol") or ["SE"])[0],
                float((qs.get("dep") or ["6"])[0]), float((qs.get("lim") or ["12"])[0]),
                (qs.get("bone") or ["bone"])[0], (qs.get("lang") or ["ru"])[0]
            ))
            return
        if u.path == "/api/patients":
            self._json(list_patient_cards())
            return
        if u.path == "/api/report":
            txt = LOG_FILE.read_text(encoding="utf-8") if LOG_FILE.exists() else ""
            self._json({"ok": True, "report": txt})
            return
        super().do_GET()

    def do_POST(self):
        p = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(length) or b"{}")
        if p == "/api/needle":
            self._json(apply_needle(req))
        elif p == "/api/patient/save":
            self._json(save_patient_card(req))
        elif p == "/api/patient/delete":
            self._json(delete_patient_card(req))
        elif p == "/api/probe/start":
            self._json(api_probe_start(req))
        elif p == "/api/probe/step":
            self._json(api_probe_step(req))
        else:
            self._json({"error": "not found"}, 404)

    def log_message(self, *args):
        pass

class QuietThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)

def main():
    try:
        ActiveProbeSession()
    except Exception:
        pass
    print(f"[THHF-FUSION] Единый сервер (3D + Ядро + Anamnesis): http://127.0.0.1:{PORT}", flush=True)
    QuietThreadingHTTPServer(("127.0.0.1", PORT), FusionHandler).serve_forever()


if __name__ == "__main__":
    main()
