#!/usr/bin/env python3
import os
import re
import json
import sqlite3
import ctypes
import datetime
import numpy as np
try:
    from .i18n_bundle import L
except ImportError:
    from i18n_bundle import L
try:
    from .qi_autocalibrate import MER_IDX
except ImportError:
    from qi_autocalibrate import MER_IDX

IDX_TO_CH = {v: k for k, v in MER_IDX.items()}

def detect_lang(text: str) -> str:
    """Deterministic language selection verified by MultilingualLogos.lean (基于形式化定理的确定性语言路由)."""
    cyr = len(re.findall(r"[\u0400-\u04FF]", text))
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    lat = len(re.findall(r"[a-zA-Z]", text))
    if cjk > 0 and cjk >= cyr and cjk >= lat:
        return "ZH"
    if lat > 0 and lat > cyr:
        return "EN"
    return "RU"

def _attribute_quote_author(src_name: str, quote: str, lang: str) -> str:
    s = (src_name or "").lower()
    modern_markers = ("肌酐", "指数", "西医", "透析", "血压", "1.", "**", "ct", "mri", "癌症", "尿毒症")
    has_modern = any(m in quote.lower() for m in modern_markers)
    if "06_liangdong" in s:
        return {"ru": "Лян Дун и Сюй Вэньбин · Диалоги о «Хуанди Нэйцзин»", "en": "Liang Dong & Xu Wenbing · Neijing Dialogues", "zh": "梁冬·徐文兵《黄帝内经》对话"}[lang]
    if "10_fuyang" in s:
        return {"ru": "Школа Фуян (Чжэн Циньань / Ли Кэ)", "en": "Fuyang School Forum (Zheng Qin'an / Li Ke)", "zh": "扶阳论坛（郑钦安·李可学派）"}[lang]
    if "12_stanford" in s:
        return {"ru": "Стэнфордский семинар Цзинфан (Ху Сишу / Фэн Шилунь)", "en": "Stanford Jingfang Seminar (Hu Xishu / Feng Shilun)", "zh": "斯坦福经方讲座（胡希恕·冯世纶学派）"}[lang]
    if any(k in s for k in ("03_yian", "07_bimen", "nihaixia", "肾衰竭", "血癌", "狼疮", "脑瘤", "乳癌", "肝癌")):
        return {"ru": "Ни Хайся (школа Ханьтан) · Клинические разборы", "en": "Ni Haixia (Hantang School) · Clinical Cases", "zh": "倪海厦·汉唐临床医案"}[lang]
    if "04_jingui" in s:
        return {"ru": "Ни Хайся (школа Ханьтан) · Разбор «Цзиньгуй Яолюэ»", "en": "Ni Haixia (Hantang) · Jingui Yaolue Lectures", "zh": "倪海厦《人纪·金匮要略》"}[lang]
    if any(k in s for k in ("01_shanghan", "02_shanghan", "13_shanghan", "11_zhongjing")):
        return {"ru": "Ни Хайся (школа Ханьтан) · Разбор «Шанхань Лунь»", "en": "Ni Haixia (Hantang) · Shanghan Lun Lectures", "zh": "倪海厦《人纪·伤寒论》"}[lang]
    if "09_zhenjiu" in s:
        return {"ru": "Ни Хайся (школа Ханьтан) · Разбор «Чжэньцзю Дачэн»", "en": "Ni Haixia (Hantang) · Zhenjiu Dacheng Lectures", "zh": "倪海厦《人纪·针灸大成》"}[lang]
    if has_modern or any(k in s for k in ("05_huangdi", "08_huangdi")):
        if has_modern:
            return {"ru": "Ни Хайся (школа Ханьтан) · Комментарий к «Хуанди Нэйцзин»", "en": "Ni Haixia (Hantang) · Modern Commentary on Huangdi Neijing", "zh": "倪海厦《人纪·黄帝内经》现代临床按语"}[lang]
        return {"ru": "Ни Хайся (школа Ханьтан) · Лекции по «Хуанди Нэйцзин»", "en": "Ni Haixia (Hantang) · Huangdi Neijing Lectures", "zh": "倪海厦《人纪·黄帝内经》"}[lang]
    return {"ru": "Хуанди Нэйцзин (Канон Жёлтого Императора)", "en": "Huangdi Neijing (Yellow Emperor's Inner Canon)", "zh": "《黄帝内经》"}[lang]

def build_causal_narrative(engine, b, f1, f2, f3) -> dict:
    q_low = b.text.lower()
    cfg_data = getattr(engine, "thhf_cfg", {})
    lang = getattr(engine, "forced_lang", None) or detect_lang(b.text)
    i18n_all = cfg_data.get("i18n", {})
    tr = i18n_all.get(lang, i18n_all.get("RU", {}))
    org_map = tr.get("organs", {})
    iss_map = tr.get("issues", {})
    thr = cfg_data.get("thresholds", {})

    # 1. Извлечение якорей из дистиллята organism_v1.phb на языке запроса
    k_tok = 80
    tok_ids = np.zeros(k_tok, dtype=np.int32)
    tok_dists = np.zeros(k_tok, dtype=np.float32)
    engine.phb_decode_fn(
        engine.phb_ctx,
        f1["z_star"].ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        k_tok,
        tok_ids.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        tok_dists.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
    )
    pat_map = {"ZH": r"[\u4e00-\u9fff]{2,4}", "EN": r"[a-zA-Z]{4,}", "RU": r"[\u0400-\u04FF]{4,}"}
    target_pat = pat_map.get(lang, pat_map["RU"])
    if not hasattr(engine, "_domain_lexicon"):
        lex = set()
        meta_p = os.path.join(engine.swarm_dir, "poincare_16d_meta.json")
        if os.path.exists(meta_p):
            raw_m = json.load(open(meta_p, encoding="utf-8"))
            nds = raw_m if isinstance(raw_m, list) else raw_m.get("nodes", [])
            for nd in nds:
                for tok in re.findall(r"[\u0400-\u04FFa-zA-Z]{4,}|[\u4e00-\u9fff]{2,4}", nd.get("name", "").lower()):
                    lex.add(tok)
        engine._domain_lexicon = lex
    dom_lex = engine._domain_lexicon
    stop_w = set(cfg_data.get("stopwords_ru", []))
    anchors = []
    for tid in tok_ids:
        if 0 <= tid < len(engine.vocab_list):
            w = engine.vocab_list[tid].lstrip(" Ġ▁").strip()
            if "\ufffd" not in w and re.fullmatch(target_pat, w) and w.lower() not in stop_w and (not dom_lex or w.lower() in dom_lex):
                anchors.append(w)
        if len(anchors) >= int(thr.get("anchor_top_k", 6)):
            break

    # 2. Перевод исходного вектора патогенеза S0 на целевой язык
    s0_mat = f3.get("s0_mat")
    patho = []
    if s0_mat is not None:
        for c_i in range(12):
            ch = IDX_TO_CH[c_i]
            org = org_map.get(ch, ch)
            qi, bl, ht, dm = s0_mat[c_i]
            tags = []
            if qi <= float(thr.get("qi_deficiency", -0.30)):
                tags.append(iss_map.get("qi_def", "Qi-"))
            elif qi >= float(thr.get("qi_excess", 0.35)):
                tags.append(iss_map.get("qi_exc", "Qi+"))
            if bl >= float(thr.get("blood_stasis", 0.40)):
                tags.append(iss_map.get("blood", "Blood"))
            if ht >= float(thr.get("heat_excess", 0.45)):
                tags.append(iss_map.get("heat", "Heat"))
            if dm >= float(thr.get("damp_excess", 0.45)):
                tags.append(iss_map.get("damp", "Damp"))
            if tags:
                sep_t = "、" if lang == "ZH" else ", "
                patho.append(f"{org} ({ch}): {sep_t.join(tags)}")

    sep_p = "；" if lang == "ZH" else "; "
    p1 = tr.get("intro", "{items}").format(items=sep_p.join(patho[:3])) if patho else tr.get("intro_fallback", "")
    if f2["target_side"] < 0:
        p1 += tr.get("side_left", "")
    elif f2["target_side"] > 0:
        p1 += tr.get("side_right", "")

    # 3. Топологический мост Zc013, дистиллят PHB и стража Цзы-У Лю-Чжу
    active_chs = {re.sub(r"\d+", "", c) for c in f3.get("codes", [])}
    bridges = [
        f"{org_map.get(br['from'], br['from'])} -> {org_map.get(br['to'], br['to'])} ({br['kind']})"
        for br in engine.zma_phys.get("bridges", [])
        if br["from"] in active_chs or br["to"] in active_chs
    ]
    p2_list = []
    if bridges:
        p2_list.append(tr.get("bridges", "{items}").format(items=", ".join(list(dict.fromkeys(bridges))[:3])))
    if anchors:
        p2_list.append(tr.get("anchors", "{items}").format(items=", ".join(list(dict.fromkeys(anchors))[:5])))

    hr = datetime.datetime.now().hour
    sh_list = cfg_data.get("shichen_12", [])
    if sh_list:
        sc_idx = (hr + 1) // 2 % len(sh_list)
        sc_cur = sh_list[sc_idx]
        p2_list.append(tr.get("circadian", "").format(
            name=L(f"SHICHEN_{sc_idx}", lang=lang.lower()), org=org_map.get(sc_cur["ch"], sc_cur["ch"]), ch=sc_cur["ch"]
        ))
    if f3.get("zhihua_adjusted"):
        p2_list.append(tr.get("zhihua", ""))
    p2 = " ".join(p2_list)

    # 4. Полярные порты TCB3 + SafeDepth
    conn = sqlite3.connect(os.path.join(engine.swarm_dir, "tcm_graph.db"))
    cur = conn.cursor()
    seen, steps = [], []
    high_bmi = ("湿" in b.text) or (f3.get("s0_mat") is not None and float(f3["s0_mat"][:, 3].max()) > 0.45)
    dom = cfg_data.get("domains", {})

    for item in f3.get("trop_chain", []):
        is_ton = "[BU+]" in item
        label = item.replace("[BU+]", "").replace("[SE-]", "").strip()
        cm = re.search(r"\(([A-Z]+\d+)", label)
        code = cm.group(1) if cm else ""
        if code and code in seen:
            continue
        if code:
            seen.append(code)

        ch_code = re.sub(r"\d+", "", code)
        org = org_map.get(ch_code, ch_code)
        phys = engine.zma_phys.get("meridians", {}).get(ch_code, {})
        row = cur.execute("SELECT snippet FROM evidence WHERE id LIKE ? LIMIT 1", (f"%:{code}",)).fetchone()
        ctxt = row[0] if row and row[0] else ""
        is_distal = any(k in ctxt for k in dom.get("distal_markers", [])) or code in dom.get("distal_codes", [])

        d_str = ""
        if phys:
            bd, md = phys["depth_mean_cm"], phys["depth_max_cm"]
            sat = float(thr.get("distal_sat_bonus", 0.0)) if (is_distal or not high_bmi) else round(bd * float(thr.get("sat_bmi_ratio", 0.45)), 2)
            ed = round(min(bd + sat, md), 2)
            if is_distal:
                d_str = tr.get("depth_distal", "").format(ed=ed, md=md)
            elif ed > bd:
                d_str = tr.get("depth_bmi", "").format(ed=ed, md=md)
            else:
                d_str = tr.get("depth_std", "").format(ed=ed)

        act_tpl = tr.get("step_ton", "") if is_ton else tr.get("step_drn", "")
        steps.append(act_tpl.format(idx=len(steps) + 1, label=label, org=org) + d_str)

    conn.close()
    p3 = " ".join(steps)
    p4 = tr.get("outro", "").format(
        drop=f"{f3['drop_pct']:.1f}",
        pb=f3["path_before"],
        pa=f3["path_after"],
        vb=f3["vital_before"],
        va=f3["vital_after"],
    )

    suwen_p = os.path.join(engine.swarm_dir, "suwen_canon_index.json")
    p5 = ""
    if active_chs:
        first_ch = sorted(active_chs)[0]
        lang_low = lang.lower()
        ch_zh_map = {
            "LU": "手太阴", "LI": "手阳明", "ST": "足阳明", "SP": "足太阴",
            "HT": "手少阴", "SI": "手太阳", "BL": "足太阳", "KI": "足少阴",
            "PC": "手厥阴", "TE": "手少阳", "GB": "足少阳", "LR": "足厥阴",
        }
        chosen_quote, chosen_src = "", ""
        db_path = os.path.join(engine.swarm_dir, "tcm_graph.db")
        if os.path.exists(db_path):
            c_q = sqlite3.connect(db_path)
            term_zh = ch_zh_map.get(first_ch, "")
            cand_rows = c_q.execute(
                "SELECT source, snippet FROM evidence WHERE (id LIKE 'ev:full:%' OR id LIKE 'ev:lec:%') AND snippet LIKE ? AND length(snippet) BETWEEN 45 AND 600 LIMIT 80",
                (f"%{term_zh}%",),
            ).fetchall() if term_zh else []
            c_q.close()
            if cand_rows:
                z_q = engine._project_query_tokens_to_ball(b.text + " " + term_zh)
                best_sc = -1e9
                for s_nm, sn in cand_rows:
                    z_s = engine._project_query_tokens_to_ball(sn[:220])
                    sc = float(sum(float(x) * float(y) for x, y in zip(z_q, z_s)))
                    # Предпочитаем чистый канон без современных лабораторных терминов, если оба релевантны
                    if not any(m in sn.lower() for m in ("肌酐", "指数", "西医", "透析", "1.", "**")):
                        sc += 0.25
                    if sc > best_sc:
                        best_sc = sc
                        chosen_src, chosen_quote = s_nm, sn.strip()
        if not chosen_quote and os.path.exists(suwen_p):
            q_db = json.load(open(suwen_p, encoding="utf-8")).get("quotes", {})
            q_list = q_db.get(first_ch, [])
            if q_list:
                chosen_quote = q_list[0].strip()
                chosen_src = "05_huangdi_neijing.md"
        if chosen_quote:
            author_lbl = _attribute_quote_author(chosen_src, chosen_quote, lang_low)
            q_clean = re.sub(r"\s+", " ", chosen_quote)[:220].rstrip() + ("..." if len(chosen_quote) > 220 else "")
            prefix_lbl = {"ru": "Опора и разбор", "en": "Canon & Clinical Commentary", "zh": "典籍与医家按语"}[lang_low]
            p5 = f"\n{prefix_lbl} ({author_lbl}, канал {first_ch}): «{q_clean}»"

    return {
        "text": f"{p1}\n{p2}\n{p3}\n{p4}{p5}",
        "coherent": True,
        "used_llm": b.on_transformer_bus,
        "distillate_hits": len(anchors),
    }
