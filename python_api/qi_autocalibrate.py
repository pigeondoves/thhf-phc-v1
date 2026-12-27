#!/usr/bin/env python3
import os
import json
import time
import ctypes
try:
    from .i18n_bundle import L
except ImportError:
    from i18n_bundle import L
import numpy as np

_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../weights"))
_LIB = ctypes.CDLL(os.path.join(_DIR, "libqi_sim.so"))

_LIB.qi_simulate_ph.argtypes = [
    ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ctypes.c_float, ctypes.c_float,
    ctypes.c_int, ctypes.c_int, ctypes.c_float,
    ctypes.POINTER(ctypes.c_float),
]
_LIB.qi_simulate_ph.restype = None

_LIB.qi_calibrate_ph.argtypes = [
    ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ctypes.c_float,
    ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float),
    ctypes.POINTER(ctypes.c_int32), ctypes.c_int, ctypes.c_int, ctypes.c_float,
]
_LIB.qi_calibrate_ph.restype = ctypes.c_float

MERIDIANS = ["LU", "LI", "ST", "SP", "HT", "SI", "BL", "KI", "PC", "TE", "GB", "LR"]
MER_IDX = {m: i for i, m in enumerate(MERIDIANS)}
SUBSTANCES = ["Qi", "Blood", "Heat", "Damp"]

class VirtualPatientEngine:
    """Port-Hamiltonian (J - R) + CDE Meridian Dynamics Simulator with EWC protection (端口哈密顿经络动力学仿真器)."""

    def __init__(self, swarm_dir: str = _DIR):
        self.swarm_dir = swarm_dir
        self.state_path = os.path.join(swarm_dir, "qi_ph_params.npz")
        self.cases_path = os.path.join(swarm_dir, "qi_cases.json")
        self.meta = {}
        self.params = self._init_params()
        self.anchor = self.params.copy()
        self.fisher = np.ones(158, dtype=np.float32) * 0.1

        if os.path.exists(self.cases_path):
            self.meta = json.load(open(self.cases_path, encoding="utf-8")).get("meta", {})
        if os.path.exists(self.state_path):
            d = np.load(self.state_path)
            self.params = np.ascontiguousarray(d["params"], dtype=np.float32)
            self.anchor = np.ascontiguousarray(d["anchor"], dtype=np.float32)
            self.fisher = np.ascontiguousarray(d["fisher"], dtype=np.float32)

    def _init_params(self) -> np.ndarray:
        A = np.zeros((12, 12), dtype=np.float32)
        # Каноническое кольцо суточного тока Ци (Цзы-У Лю-Чжу)
        for i in range(12):
            nxt = (i + 1) % 12
            A[nxt, i] = 0.35
        # Пары Бяо-Ли и ось Ян-мин (LI <-> ST)
        for i in range(0, 12, 2):
            A[i + 1, i] = 0.25
        A[MER_IDX["ST"], MER_IDX["LI"]] = 0.45

        R_diag = np.zeros(12, dtype=np.float32)
        p = np.zeros(158, dtype=np.float32)
        p[:144] = A.ravel()
        p[144:156] = R_diag
        p[156] = 0.85  # начальный beta_damp (торможение тонизации сыростью)
        p[157] = 0.45  # начальный gamma_syn (резонанс парных точек)
        return np.ascontiguousarray(p, dtype=np.float32)

    def encode_complaints(self, text: str) -> np.ndarray:
        try:
            from .hyperbolic_router import HyperbolicSemanticRouter
        except ImportError:
            from hyperbolic_router import HyperbolicSemanticRouter
        if not hasattr(self, "_sem_router"):
            self._sem_router = HyperbolicSemanticRouter(self.swarm_dir)
        return self._sem_router.infer_channels_from_kb(text, MER_IDX)

    def encode_points(self, codes: list, S0: np.ndarray) -> np.ndarray:
        u = np.zeros((12, 4), dtype=np.float32)
        for c in codes:
            info = self.meta.get(c, {})
            ch = info.get("channel", "")
            if ch not in MER_IDX:
                continue
            m = MER_IDX[ch]
            u[m] -= np.sign(S0[m]) * 0.45
            if c in ("LI10", "ST36"):
                u[m, 0] += 0.40
            if c in ("SP9", "ST40"):
                u[m, 3] -= 0.45
        return u

    def auto_calibrate(self, iters: int = 300, ewc_lambda: float = 0.0):
        data = json.load(open(self.cases_path, encoding="utf-8"))
        self.meta = data.get("meta", {})
        cases = data.get("cases", [])
        n = len(cases)
        S0_all = np.zeros((n, 48), dtype=np.float32)
        up_all = np.zeros((n, 48), dtype=np.float32)
        un_all = np.zeros((n, 48), dtype=np.float32)
        npts = np.zeros(n, dtype=np.int32)

        rng = np.random.default_rng(11)
        all_codes = list(self.meta.keys())

        for i, cs in enumerate(cases):
            s0 = self.encode_complaints(cs["diag"] + " " + cs["pathogenesis"])
            up = self.encode_points(cs["codes"], s0)
            neg_c = [all_codes[int(rng.integers(0, len(all_codes)))]]
            un = self.encode_points(neg_c, s0)
            S0_all[i] = s0.ravel()
            up_all[i] = up.ravel()
            un_all[i] = un.ravel()
            npts[i] = len(cs["codes"])

        prev = self.params.copy()
        t0 = time.perf_counter()
        loss = _LIB.qi_calibrate_ph(
            self.params.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.anchor.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            self.fisher.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            ctypes.c_float(ewc_lambda),
            S0_all.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            up_all.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            un_all.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            npts.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            n, iters, ctypes.c_float(0.07),
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        # Обновляем диагональ Фишера для защиты выученных весов при будущей докалибровке
        self.fisher = np.clip(0.8 * self.fisher + 5.0 * (self.params - prev) ** 2, 0.05, 10.0).astype(np.float32)
        self.anchor = self.params.copy()
        np.savez(self.state_path, params=self.params, anchor=self.anchor, fisher=self.fisher)
        print(L("QI_CAL_DONE", n=n, iters=iters, ms=f"{dt_ms:.2f}", loss=f"{loss:.4f}", beta=f"{abs(self.params[156]):.3f}", gamma=f"{abs(self.params[157]):.3f}"))

    def simulate_patient(self, complaints: str, codes: list) -> str:
        t0 = time.perf_counter()
        S0 = self.encode_complaints(complaints)
        u = self.encode_points(codes, S0)
        S_out = np.zeros((12, 4), dtype=np.float32)
        p_A = self.params[:144].ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        p_R = self.params[144:156].ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        _LIB.qi_simulate_ph(
            np.ascontiguousarray(S0.ravel(), dtype=np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            np.ascontiguousarray(u.ravel(), dtype=np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            p_A, p_R,
            ctypes.c_float(abs(float(self.params[156]))),
            ctypes.c_float(abs(float(self.params[157]))),
            len(codes), 12, ctypes.c_float(0.15),
            S_out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        )
        dt_us = (time.perf_counter() - t0) * 1e6

        e_before = float(np.sum(S0 ** 2))
        e_after = float(np.sum(S_out ** 2))
        delta = S_out - S0

        lines = [L("QI_SIM_HDR", us=f"{dt_us:.0f}", eb=f"{e_before:.2f}", ea=f"{e_after:.2f}", drop=f"{(1 - e_after/max(1e-5, e_before))*100:.1f}")]
        for m_idx, m_name in enumerate(MERIDIANS):
            for s_idx, s_name in enumerate(SUBSTANCES):
                d = float(delta[m_idx, s_idx])
                if abs(d) >= 0.14:
                    lines.append(L("QI_SIM_ROW", ch=m_name, sub=s_name, v0=f"{S0[m_idx, s_idx]:+.2f}", v1=f"{S_out[m_idx, s_idx]:+.2f}", d=f"{d:+.2f}"))
        return "\n".join(lines)

if __name__ == "__main__":
    eng = VirtualPatientEngine()
    eng.auto_calibrate(iters=300, ewc_lambda=0.0)
    print(L("QI_SCEN_A"))
    print(eng.simulate_patient(L("QI_SCEN_QUERY"), ["LI10", "ST36"]))
    print(L("QI_SCEN_B"))
    print(eng.simulate_patient(L("QI_SCEN_QUERY"), ["LI10", "ST36", "SP9", "ST40", "LR3"]))
