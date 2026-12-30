#!/usr/bin/env python3
import os, re, json, datetime, tempfile
try:
    from .i18n_bundle import L, _BUNDLE
except ImportError:
    from i18n_bundle import L, _BUNDLE

THREAD_FILE = os.path.join(tempfile.gettempdir(), "thhf_active_thread.jsonl")

class AnamnesisManager:
    def __init__(self, root_dir: str):
        self.anamnesis_dir = os.path.join(root_dir, "anamnesis")
        os.makedirs(self.anamnesis_dir, exist_ok=True)
        existing = [f for f in os.listdir(self.anamnesis_dir) if f.endswith(".md")]
        auto_id = f"patient_{len(existing) + 1:03d}"
        self.patient_id = auto_id
        self.lang = _BUNDLE.default_lang
        self.state = self._default_state(auto_id)
        self.reset_thread()

    def _default_state(self, pid: str) -> dict:
        return {
            "patient_id": pid, "high_bmi": False, "side": "neutral",
            "vital_qi": 650, "path_energy": 240, "is_guofied": False,
            "active_symptoms": [], "history_notes": [],
        }

    def reset_thread(self):
        if os.path.exists(THREAD_FILE):
            os.remove(THREAD_FILE)

    def _card_path(self, pid: str) -> str:
        safe = re.sub(r"[^\w\-]", "_", pid.strip().lower(), flags=re.UNICODE) or "default"
        return os.path.join(self.anamnesis_dir, f"{safe}.md")

    def open_patient(self, pid: str) -> str:
        self.ephemeral = not bool((pid or "").strip()) or str(pid).strip().startswith("patient_")
        old_p = self._card_path(self.patient_id)
        was_auto = self.patient_id.startswith("patient_") and len(self.state["active_symptoms"]) > 0
        self.patient_id = pid.strip()
        self.lang = getattr(self, "locked_lang", None) or _BUNDLE.detect_lang(self.patient_id)
        p = self._card_path(self.patient_id)
        if was_auto and not os.path.exists(p):
            self.state["patient_id"] = self.patient_id
            if os.path.exists(old_p):
                os.remove(old_p)
            self.save_card()
            return L("ANAM_TRANSFERRED", lang=self.lang, fname=os.path.basename(p))
        if os.path.exists(p):
            raw = open(p, encoding="utf-8").read()
            m = re.search(r"```json\n(.*?)\n```", raw, flags=re.DOTALL)
            if m:
                self.state = json.loads(m.group(1))
                return L("ANAM_LOADED", lang=self.lang, fname=os.path.basename(p), vital=self.state["vital_qi"], guofied=self.state["is_guofied"])
        self.state = self._default_state(self.patient_id)
        self.save_card()
        return L("ANAM_CREATED", lang=self.lang, fname=os.path.basename(p))

    def log_turn(self, role: str, text: str):
        rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "patient": self.patient_id, "role": role, "text": text}
        with open(THREAD_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def _router(self):
        if not hasattr(self, "_sem"):
            try:
                from .hyperbolic_router import HyperbolicSemanticRouter
            except ImportError:
                from hyperbolic_router import HyperbolicSemanticRouter
            self._sem = HyperbolicSemanticRouter(os.path.join(os.path.dirname(self.anamnesis_dir), "weights"))
        return self._sem

    def update_from_query(self, q: str) -> dict:
        self.lang = getattr(self, "locked_lang", None) or _BUNDLE.detect_lang(q)
        self.log_turn("user", q)
        flags = self._router().classify_intent(q)

        if flags.get("lethal"):
            self.state["vital_qi"] = 0
            self.state["path_energy"] = 1000
            self.state["is_guofied"] = True
            self.state["history_notes"].append(f"[{datetime.date.today()}] {L('NOTE_TERMINAL', lang=self.lang)}: {q}")
            self.save_card()
            return {"blocked": True, "reason": "isGuofied = true"}

        if flags.get("resolved"):
            for s in self.state["active_symptoms"]:
                s["superseded"] = True
            self.state["history_notes"].append(f"[{datetime.date.today()}] {L('NOTE_SUPERSEDED', lang=self.lang)}: {q}")

        if flags.get("high_bmi"):
            self.state["high_bmi"] = True
        if flags.get("left_side"):
            self.state["side"] = "left"
        elif flags.get("right_side"):
            self.state["side"] = "right"

        self.state["active_symptoms"].append({"text": q, "superseded": False})
        return {"blocked": False}

    def build_contextual_query(self, raw_q: str) -> str:
        active_texts = [(s["text"] if isinstance(s, dict) else str(s)) for s in self.state["active_symptoms"] if not (isinstance(s, dict) and s.get("superseded"))][-2:]
        poles = self._router().cfg.get("canonical_poles", {})
        const_tags = []
        if self.state["high_bmi"]:
            const_tags.append(poles.get("high_bmi", ""))
        if self.state["side"] == "left":
            const_tags.append(poles.get("left_side", ""))
        elif self.state["side"] == "right":
            const_tags.append(poles.get("right_side", ""))
        joined = " ".join(active_texts + [c for c in const_tags if c])
        return joined if joined else raw_q

    def commit_outcome(self, qi_fiber: dict, summary: str):
        if "vital_after" in qi_fiber:
            self.state["vital_qi"] = qi_fiber["vital_after"]
            self.state["path_energy"] = qi_fiber["path_after"]
        self.state["history_notes"].append(f"[{datetime.date.today()}] {summary}")
        self.log_turn("doctor", summary)
        self.save_card()

    def save_card(self, force: bool = False):
        if (getattr(self, "ephemeral", False) or str(self.patient_id).startswith("patient_")) and not force:
            return
        p = self._card_path(self.patient_id)
        lg = self.lang
        active_lines = [
            f"- {'~~[SUPERSEDED]~~ ' if (isinstance(s, dict) and s.get('superseded')) else '**[ACTIVE]** '}{s['text'] if isinstance(s, dict) else s}"
            for s in self.state["active_symptoms"][-10:]
        ]
        hist_lines = [f"- {h}" for h in self.state["history_notes"][-12:]]
        status_str = L("STATUS_GUOFIED", lang=lg) if self.state["is_guofied"] else L("STATUS_ALIVE", lang=lg)
        bmi_str = L("CARD_BMI_HIGH", lang=lg) if self.state["high_bmi"] else L("CARD_BMI_NORM", lang=lg)
        md = (
            f"{L('CARD_TITLE', lang=lg, pid=self.patient_id)}\n\n"
            f"{L('CARD_VITAL_LABEL', lang=lg, status=status_str)}\n"
            f"{L('CARD_QI_LINE', lang=lg, vital=self.state['vital_qi'], path=self.state['path_energy'])}\n"
            f"{L('CARD_BMI_LINE', lang=lg, bmi=bmi_str)}\n"
            f"{L('CARD_SIDE_LINE', lang=lg, side=self.state['side'])}\n\n"
            f"{L('CARD_SYMPTOMS_HDR', lang=lg)}\n"
            f"{chr(10).join(active_lines) if active_lines else L('CARD_NO_RECORDS', lang=lg)}\n\n"
            f"{L('CARD_HISTORY_HDR', lang=lg)}\n"
            f"{chr(10).join(hist_lines) if hist_lines else L('CARD_OPENED_NOTE', lang=lg)}\n\n"
            f"---\n{L('CARD_JSON_HDR', lang=lg)}\n"
            f"```json\n{json.dumps(self.state, ensure_ascii=False, indent=2)}\n```\n"
        )
        open(p, "w", encoding="utf-8").write(md)
