inductive HoTTCost where
  | finite (val : Nat)
  | hole
  deriving DecidableEq, Repr

def composeCost : HoTTCost → HoTTCost → HoTTCost
  | HoTTCost.hole, _ => HoTTCost.hole
  | _, HoTTCost.hole => HoTTCost.hole
  | HoTTCost.finite a, HoTTCost.finite b => HoTTCost.finite (a + b)

inductive MeridianPath : Nat → Nat → Type where
  | refl (s : Nat) : MeridianPath s s
  | step {s₁ s₂ : Nat} (cost : HoTTCost) : MeridianPath s₁ s₂
  | trans {s₁ s₂ s₃ : Nat} : MeridianPath s₁ s₂ → MeridianPath s₂ s₃ → MeridianPath s₁ s₃

def pathCost {s₁ s₂ : Nat} : MeridianPath s₁ s₂ → HoTTCost
  | MeridianPath.refl _ => HoTTCost.finite 0
  | MeridianPath.step c => c
  | MeridianPath.trans p q => composeCost (pathCost p) (pathCost q)

structure FibrationSection5 where
  phi0_db   : HoTTCost
  phi1_ball : HoTTCost
  phi2_cnb  : HoTTCost
  phi3_qi   : HoTTCost
  phi4_logo : HoTTCost

def FibrationSection5.toSinglePath (sec : FibrationSection5) : MeridianPath 0 5 :=
  MeridianPath.trans (MeridianPath.step (s₁ := 0) (s₂ := 1) sec.phi0_db)
    (MeridianPath.trans (MeridianPath.step (s₁ := 1) (s₂ := 2) sec.phi1_ball)
      (MeridianPath.trans (MeridianPath.step (s₁ := 2) (s₂ := 3) sec.phi2_cnb)
        (MeridianPath.trans (MeridianPath.step (s₁ := 3) (s₂ := 4) sec.phi3_qi)
          (MeridianPath.step (s₁ := 4) (s₂ := 5) sec.phi4_logo))))

theorem five_layer_fibration_collapses_to_hott_path
    (sec : FibrationSection5)
    (v0 v1 v2 v3 v4 : Nat)
    (h0 : sec.phi0_db = HoTTCost.finite v0)
    (h1 : sec.phi1_ball = HoTTCost.finite v1)
    (h2 : sec.phi2_cnb = HoTTCost.finite v2)
    (h3 : sec.phi3_qi = HoTTCost.finite v3)
    (h4 : sec.phi4_logo = HoTTCost.finite v4) :
    pathCost sec.toSinglePath = HoTTCost.finite (v0 + (v1 + (v2 + (v3 + v4)))) := by
  simp [FibrationSection5.toSinglePath, pathCost, composeCost, h0, h1, h2, h3, h4]

def verifiedTCB3AttractorSection : FibrationSection5 := {
  phi0_db   := HoTTCost.finite 0,
  phi1_ball := HoTTCost.finite 0,
  phi2_cnb  := HoTTCost.finite 0,
  phi3_qi   := HoTTCost.finite 279,
  phi4_logo := HoTTCost.finite 0
}

theorem tcb3_reduces_to_canonical_hott_path :
    pathCost verifiedTCB3AttractorSection.toSinglePath = HoTTCost.finite 279 := by
  rfl

theorem hole_obstructs_hott_path {s₁ s₂ s₃ : Nat}
    (p : MeridianPath s₁ s₂) (q : MeridianPath s₂ s₃)
    (h_hole : pathCost p = HoTTCost.hole) :
    pathCost (MeridianPath.trans p q) = HoTTCost.hole := by
  simp [pathCost, composeCost, h_hole]

#check @five_layer_fibration_collapses_to_hott_path
#check @tcb3_reduces_to_canonical_hott_path
#check @hole_obstructs_hott_path
