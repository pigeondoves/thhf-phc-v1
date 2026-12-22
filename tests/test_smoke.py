import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "python_api"))

from fibration_core import UnifiedFibrationEngine
from i18n_bundle import L

eng = UnifiedFibrationEngine(os.path.join(ROOT, "weights"))
b = eng.section(L("SMOKE_QUERY"))
print(L("SMOKE_PASS", ms=f"{b.elapsed_ms:.1f}", hits=b.speech_fiber["distillate_hits"]))
print(b.speech_fiber["text"])
eng.close()
