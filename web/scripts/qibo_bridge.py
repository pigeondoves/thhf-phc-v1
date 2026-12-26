import random
import os, sys, json, re, copy
import numpy as np
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

THHF = os.path.expanduser("~/Projects/thhf-phc-v1")
sys.path.insert(0, os.path.join(THHF, "python_api"))
from pack_organism import ensure_container_ready
from fibration_core import UnifiedFibrationEngine, QueryBase
from i18n_bundle import L

ENG = UnifiedFibrationEngine(ensure_container_ready(os.path.abspath("weights")))
_cfg = {**(getattr(ENG, "thhf_cfg", None) or {}), **(getattr(ENG, "zma_phys", None) or {})}
THRESH = {
    "syndrome": float(_cfg.get("syndrome_thresh") or _cfg.get("path_thresh") or _cfg.get("s0_thresh") or 0.35),
    "cascade": float(_cfg.get("cascade_thresh") or _cfg.get("shift_thresh") or 0.14),
    "deficiency": float(_cfg.get("def_thresh") or -0.22),
}
print(f"[NODE 1: INIT] OK THRESH={THRESH}", flush=True)
MERS = ["LU", "LI", "ST", "SP", "HT", "SI", "BL", "KI", "PC", "TE", "GB", "LR"]
BIAOLI = {"LU":"LI","LI":"LU","ST":"SP","SP":"ST","HT":"SI","SI":"HT","BL":"KI","KI":"BL","PC":"TE","TE":"PC","GB":"LR","LR":"GB"}
AXIS = {"Qi": 0, "Blood": 1, "Heat": 2, "Damp": 3, "Dampness": 3}
PROMPTS = {"ru": "любой случай пациента", "en": "any patient case", "zh": "任意患者医案"}
ST = {"idx": 0, "q": "", "vital": 480, "guofied": False, "needles": [], "needles_log": [], "history_blocks": [], "state": {m: [0.0, 0.0, 0.0, 0.0] for m in MERS}, "initial_sick": set(), "healed": set(), "fibers": None}

LOG_FILE = "/root/Projects/qibo-apprentice-3d/session_history.log"
def jlog(line, reset=False):
    with open(LOG_FILE, "w" if reset else "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")

def make_case(lang="ru", custom_q=""):
    lang = lang if lang in PROMPTS else "ru"
    seed = random.randint(1000, 9999999)
    q = (custom_q or "").strip() or f"{PROMPTS[lang]} [seed:{seed}]"
 
    ENG.forced_lang = lang.upper()
    b = QueryBase(ST['idx'] + 1, q, True)
    f0 = ENG.phi0_db(b)
    f1 = ENG.phi1_ball(b, f0)
    f2 = ENG.phi2_connectome(b, f0, f1)
    f3 = ENG.phi3_qi(b, f0, f2)
    f4 = ENG.phi4_speech(b, f0, f1, f2, f3)

    s0 = f3.get("s0_mat") if f3.get("s0_mat") is not None else ENG.vp.encode_complaints(q)
    v0 = int(f3.get("vital_before") or 480)
    st_map = {m: [float(round(x, 3)) for x in s0[i].tolist()] for i, m in enumerate(MERS)}
    exp = (f4 or {}).get("text", "")
    first_sent = exp.split(".")[0]
    mentioned = set(re.findall(r"\(([A-Z]{2})\)", first_sent))
    init_sick = mentioned or {m for m, v in st_map.items() if max(abs(x) for x in v) >= THRESH["syndrome"]}
    ST.update({"idx": ST["idx"] + 1, "q": q, "vital": v0, "guofied": False, "needles": [], "needles_log": [], "history_blocks": [], "state": st_map, "initial_sick": init_sick, "healed": set(), "fibers": (b, f0, f1, f2, f3)})
    tgt = {m: v for m, v in st_map.items() if sum(abs(x) for x in v) > 0.14} or {"ST": [-0.55, 0.6, 0.7, 0.75]}
    short = re.split(r"(?:Применён закон|Applied law|运用.*律|На 1-м шаге|At step 1|第1步|Каноническая опора|Canonical support|经典依据)", exp)[0].strip()
    print(f"[NODE 2: CASE #{ST['idx']}] lang={lang} mers={list(tgt.keys())} vital={v0}", flush=True)
    init_blk = f"=== [ПРОТОКОЛ КЕЙСА #{ST['idx']} ({lang.upper()}) | Жалоба: {q} | Vital={v0}] ===\nПрименённые иглы: (пока нет)\n\n=== [ИСХОДНЫЙ ОСМОТР] ===\n{exp.strip()}"
    ST["history_blocks"] = [init_blk]
    jlog(init_blk, reset=True)
    return {"id": ST["idx"], "summary": f"[{lang.upper()} #{ST['idx']}] {short}", "full": exp, "report": init_blk, "target": tgt, "vital": v0, "thresholds": THRESH}

class H(BaseHTTPRequestHandler):
    def _j(self, d):
        raw = json.dumps(d, ensure_ascii=False).encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_OPTIONS(self): self._j({"ok": 1})
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/case":
            qs = parse_qs(u.query)
            qs = parse_qs(u.query)
            self._j(make_case((qs.get("lang") or ["ru"])[0], (qs.get("q") or [""])[0]))
        elif u.path == "/api/report":
            txt = open(LOG_FILE, encoding="utf-8").read() if os.path.exists(LOG_FILE) else ""
            self._j({"ok": True, "report": txt})
        else:
            self._j({"err": 404})
    def do_POST(self):
        b_req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        lang = b_req.get("lang", "ru")
        code = str(b_req.get("code", "LU1")).upper()
        pol = str(b_req.get("polarity", "SE")).upper()
        dep = float(b_req.get("depth_mm", 6))
        lim = float(b_req.get("bone_dist_mm", 12))
        bone = str(b_req.get("bone", "bone"))
        ENG.forced_lang = lang.upper()

        if ST["fibers"] is None:
            make_case(lang)
        trial_needles = ST["needles"] + ([code] if code not in ST["needles"] else [])
        pol_short = "Се-" if (lang == "ru" and pol == "SE") else ("Бу+" if lang == "ru" else pol)
        step_tag = f"{code} [{pol_short}]"
        trial_log = ST["needles_log"] + [step_tag]

        sim = ENG.vp.simulate_patient(ST["q"] or PROMPTS.get(lang, PROMPTS["ru"]), [code])
        ch_hit = re.sub(r"[^A-Z]", "", code)[:2]

        if ch_hit in ST["state"] and dep <= lim and not ST["guofied"]:
            rel = BIAOLI.get(ch_hit)
            for c_target, w_eff in ((ch_hit, 1.0), (rel, 0.55)):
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

        ST["needles"] = trial_needles
        ST["needles_log"] = trial_log
        qi_before = ST["state"].get(ch_hit, [0.0])[0] if ch_hit in ST["state"] else 0.0
        if pol == "SE" and qi_before < -0.22:
            delta_v = -55
        elif pol == "SE":
            delta_v = int(round(12 + drop_pct * 8)) if ST["vital"] < 550 else -10
        else:
            delta_v = max(20, int(round(32 + drop_pct * 10)))

        org_names = {
            "ru": {"LU":"Лёгкие","LI":"Толстый кишечник","ST":"Желудок","SP":"Селезёнка","HT":"Сердце","SI":"Тонкий кишечник","BL":"Мочевой пузырь","KI":"Почки","PC":"Перикард","TE":"Сан-Цзяо","GB":"Желчный пузырь","LR":"Печень"},
            "en": {"LU":"Lung","LI":"Large Intestine","ST":"Stomach","SP":"Spleen","HT":"Heart","SI":"Small Intestine","BL":"Bladder","KI":"Kidney","PC":"Pericardium","TE":"Triple Energizer","GB":"Gallbladder","LR":"Liver"},
            "zh": {"LU":"肺","LI":"大肠","ST":"胃","SP":"脾","HT":"心","SI":"小肠","BL":"膀胱","KI":"肾","PC":"心包","TE":"三焦","GB":"胆","LR":"肝"}
        }.get(lang, {})

        qb, f0, f1, f2, f3_orig = ST["fibers"]
        qb_step = copy.deepcopy(qb)
        qb_step.query = f"{ST['q']} | {step_tag}"
        f3_cur = copy.deepcopy(f3_orig)
        f3_cur["s0_mat"] = np.array([ST["state"][m] for m in MERS], dtype=np.float32)
        f3_cur["vital_before"] = ST["vital"]
        f4_cur = ENG.phi4_speech(qb_step, f0, f1, f2, f3_cur)
        new_speech = (f4_cur or {}).get("text", "")

        speech_first = new_speech.split(".")[0] if new_speech else ""
        still_in_speech = set(re.findall(r"\(([A-Z]{2})\)", speech_first))
        th_syn = THRESH["syndrome"]
        newly_healed = []
        for m in list(ST["initial_sick"]):
            if m not in ST["healed"] and (max(abs(x) for x in ST["state"][m]) < th_syn or m not in still_in_speech):
                ST["healed"].add(m)
                ST["state"][m] = [0.0, 0.0, 0.0, 0.0]
                newly_healed.append(f"{org_names.get(m, m)} ({m})")

        all_cured = len(ST["initial_sick"]) > 0 and ST["initial_sick"].issubset(ST["healed"]) and all(max(abs(x) for x in v) < th_syn for v in ST["state"].values())
        if all_cured:
            for m in MERS:
                ST["state"][m] = [0.0, 0.0, 0.0, 0.0]

        bonus_v = 120 if all_cured else 40 * len(newly_healed)
        delta_v += bonus_v
        ST["vital"] = max(0, min(1000, ST["vital"] + delta_v))

        if ST["vital"] == 0:
            ST["guofied"] = True
            msg = f"[{L('STATUS_GUOFIED', lang=lang)}] VitalQi -> 0 ({step_tag}): истощение ресурса! {L('BLOCK_EXISTING', lang=lang)}"
            self._j({"ok": False, "critical": True, "warn": False, "vital": 0, "verdict": msg, "state": ST["state"], "full": f"{msg}\n\n{new_speech}"})
            return

        praise = ""
        if all_cured:
            praise = {"ru": f"🏆 ПОЗДРАВЛЯЕМ! Пациент полностью исцелён, баланс Ци и Крови восстановлен! (+{bonus_v} Vital)", "en": f"🏆 CONGRATULATIONS! Patient fully cured! (+{bonus_v} Vital)", "zh": f"🏆 恭喜！患者已完全康复！(+{bonus_v} Vital)"}.get(lang, "")
        elif newly_healed:
            joined = ", ".join(newly_healed)
            praise = {"ru": f"🎉 ОРГАН ИСЦЕЛЁН: {joined} полностью очищен от патологии! (+{bonus_v} Vital)", "en": f"🎉 ORGAN HEALED: {joined} cleared! (+{bonus_v} Vital)", "zh": f"🎉 脏腑康复：{joined} 已愈！(+{bonus_v} Vital)"}.get(lang, "")

        pol_label = {"ru": "Се- (Дренаж)" if pol == "SE" else "Бу+ (Тонизация)", "en": "SE (Drain)" if pol == "SE" else "BU (Tonify)", "zh": "泻法" if pol == "SE" else "补法"}.get(lang, pol)
        step_n = len(ST["needles_log"])
        head_praise = f"{praise}\n" if praise else ""
        step_block = (
            f"{head_praise}=== [ШАГ #{step_n} · {code} | {pol_label} | {dep:.1f} мм | Vital={ST['vital']} ({delta_v:+d})] ===\n"
            f"Цепочка рецепта: {' -> '.join(ST['needles_log'])}\n"
            f"{new_speech.strip()}"
        )
        ST["history_blocks"].insert(0, step_block)

        chain_hdr = f"=== [ПРОТОКОЛ КЕЙСА #{ST['idx']} ({lang.upper()}) | Vital={ST['vital']}] ===\nПрименённые иглы: {' -> '.join(ST['needles_log'])}\n"
        jlog(chain_hdr + "\n────────────────────────\n".join(ST["history_blocks"]), reset=True)

        full_feed = "\n\n────────────────────────\n\n".join(ST["history_blocks"])
        short_v = f"Шаг #{step_n}: {code} [{pol_label}] ({delta_v:+d} Vital)"
        verdict_txt = f"{praise} · {short_v}" if praise else f"OK {short_v}"
        print(f"[NODE 3: STEP #{step_n}] chain={' -> '.join(ST['needles_log'])} vital={ST['vital']} healed={list(ST['healed'])}", flush=True)
        self._j({"ok": True, "critical": False, "warn": False, "praise": bool(praise), "vital": ST["vital"], "verdict": verdict_txt, "state": ST["state"], "thresholds": THRESH, "full": full_feed, "report": open(LOG_FILE, encoding="utf-8").read()})

    def log_message(self, *a): pass

if __name__ == "__main__":
    HTTPServer.allow_reuse_address = True
    print("[NODE 0: LISTEN] 127.0.0.1:5174", flush=True)
    HTTPServer(("127.0.0.1", 5174), H).serve_forever()
