#!/usr/bin/env python3
import os
import sys
import subprocess

API_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(API_DIR, ".."))
WEIGHTS_DIR = os.path.join(ROOT_DIR, "weights") if os.path.exists(os.path.join(ROOT_DIR, "weights")) else ROOT_DIR

if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

try:
    from .fibration_core import UnifiedFibrationEngine
except ImportError:
    from fibration_core import UnifiedFibrationEngine
try:
    from .anamnesis_manager import AnamnesisManager
except ImportError:
    from anamnesis_manager import AnamnesisManager
try:
    from .i18n_bundle import L
except ImportError:
    from i18n_bundle import L

def render_banner(lang: str):
    os.system("cls" if os.name == "nt" else "clear")
    sep = "=" * 64
    print(sep)
    print(" THHF-PHC v1.0 | Db -> Ball B^16 -> CNB2 -> Qi -> Speech")
    print(" " + L("BANNER_SUBTITLE", lang=lang))
    print(" " + L("BANNER_HINT", lang=lang))
    print(sep + "\n")

def print_help(lang: str):
    print("\n" + L("HELP_HEADER", lang=lang))
    for k in ("HELP_CMD_TEXT", "HELP_CMD_PATIENT", "HELP_CMD_LANG", "HELP_CMD_SAVE", "HELP_CMD_SIM", "HELP_CMD_TICK", "HELP_CMD_VERIFY", "HELP_CMD_EXIT"):
        print(L(k, lang=lang))
    print()

def main():
    eng = UnifiedFibrationEngine(WEIGHTS_DIR)
    anam = AnamnesisManager(ROOT_DIR)
    render_banner(anam.lang)
    try:
        while True:
            try:
                q = input(f"{L('PROMPT_PREFIX', lang=anam.lang)} [{anam.patient_id}] > ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not q:
                continue
            if q in ("/exit", "exit", "quit"):
                anam.save_card()
                anam.reset_thread()
                break
            if q in ("/help", "help", "?"):
                print_help(anam.lang)
                continue
            if q.startswith("/lang"):
                parts = q.split()
                if len(parts) > 1 and parts[1].lower() in ("en", "ru", "zh"):
                    anam.lang = parts[1].lower()
                    anam.locked_lang = anam.lang
                    eng.forced_lang = anam.lang.upper()
                    render_banner(anam.lang)
                    print(f"[LANG] {L('LANG_SWITCHED', lang=anam.lang, target=anam.lang.upper())}\n")
                else:
                    print("\n[LANG] Usage: /lang <en|ru|zh>\n")
                continue
            if q.startswith("/patient "):
                pid = q[9:].strip()
                if pid:
                    print(f"\n[ANAMNESIS] {anam.open_patient(pid)}\n")
                continue
            if q == "/save":
                anam.save_card()
                print(f"\n[ANAMNESIS] {L('ANAM_SAVED', lang=anam.lang, pid=anam.patient_id)}\n")
                continue
            if q.startswith("/tick"):
                parts = q.split()
                hrs = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 6
                decay = hrs * 35
                anam.state["vital_qi"] = max(0, anam.state["vital_qi"] - decay)
                anam.state["path_energy"] = min(1000, anam.state["path_energy"] + decay // 2)
                if anam.state["vital_qi"] == 0 or anam.state["path_energy"] >= 1000:
                    anam.state["is_guofied"] = True
                status = L("STATUS_GUOFIED", lang=anam.lang) if anam.state["is_guofied"] else L("STATUS_ALIVE", lang=anam.lang)
                anam.save_card()
                print("\n" + L("TICK_REPORT", lang=anam.lang, hrs=hrs, status=status, vital=anam.state["vital_qi"], path=anam.state["path_energy"]) + "\n")
                continue
            if q == "/verify":
                m2l = os.path.join(API_DIR, "model_to_lean.py")
                res = subprocess.run([sys.executable, m2l], capture_output=True, text=True)
                print(f"\n{(res.stdout + res.stderr).strip()}\n")
                continue
            if q.startswith("/sim "):
                parts = [x.strip() for x in q[5:].split("|")]
                codes = [c.upper() for c in (parts[1].split() if len(parts) > 1 else ["ST36", "SP6", "LI4"])]
                print("\n" + eng.vp.simulate_patient(parts[0], codes) + "\n")
                continue

            if anam.state["is_guofied"]:
                print("\n" + L("BLOCK_EXISTING", lang=anam.lang) + "\n")
                continue

            upd = anam.update_from_query(q)
            if upd["blocked"]:
                print("\n" + L("BLOCK_NOW", lang=anam.lang) + "\n")
                continue

            ctx_q = anam.build_contextual_query(q)
            b = eng.section(ctx_q, probed_tensor=anam.state.get("probed_tensor_12x4"))
            first_line = b.speech_fiber["text"].splitlines()[0]
            anam.commit_outcome(b.qi_fiber, first_line)

            hdr = L("SECTION_HEADER", lang=anam.lang, ms=f"{b.elapsed_ms:.2f}", clusters=b.connectome_fiber["clusters"], llm=b.speech_fiber["used_llm"])
            print(f"\n{L('MODEL_PREFIX', lang=anam.lang)} {hdr}")
            print(b.speech_fiber["text"] + "\n")
    finally:
        eng.close()

if __name__ == "__main__":
    main()
