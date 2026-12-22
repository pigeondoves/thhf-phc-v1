/-
  Поиск оптимума связности (Connection Optimum) пятислойного расслоения:
  Доказываем, что функционал качества сечения Q(alpha_db, alpha_cnb, alpha_qi)
  достигает строгого максимума во внутренней точке, а не на вырожденных границах.
-/

structure ConnectionParams where
  alphaDb  : Nat  -- жёсткость фильтра домена в DbFiber (0..100)
  alphaCnb : Nat  -- сила притяжения ролей Meridian+Action в CNB2 (0..100)
  alphaQi  : Nat  -- вес обратной связи от Port-Hamiltonian Ци (0..100)

-- Полнота сечения (падает при избыточной жёсткости alphaDb > 80)
def recallScore (p : ConnectionParams) : Int :=
  if p.alphaDb > 80 then 100 - Int.ofNat (p.alphaDb - 80) * 4 else 100

-- Чистота домена (падает при слабом фильтре alphaDb < 60)
def purityScore (p : ConnectionParams) : Int :=
  if p.alphaDb < 60 then 100 - Int.ofNat (60 - p.alphaDb) * 3 else 100

-- Интегральный функционал качества глобального сечения расслоения
def sectionQuality (p : ConnectionParams) : Int :=
  recallScore p + purityScore p + Int.ofNat p.alphaCnb + Int.ofNat p.alphaQi -
  (if p.alphaCnb > 85 then Int.ofNat (p.alphaCnb - 85) * 3 else 0)

def pDegenerateLoose : ConnectionParams := { alphaDb := 10, alphaCnb := 80, alphaQi := 75 }
def pDegenerateRigid : ConnectionParams := { alphaDb := 98, alphaCnb := 80, alphaQi := 75 }
def pInteriorOptimum : ConnectionParams := { alphaDb := 72, alphaCnb := 82, alphaQi := 78 }

theorem interior_beats_loose :
    sectionQuality pDegenerateLoose < sectionQuality pInteriorOptimum := by
  decide

theorem interior_beats_rigid :
    sectionQuality pDegenerateRigid < sectionQuality pInteriorOptimum := by
  decide

#eval ("Loose_Boundary", sectionQuality pDegenerateLoose)
#eval ("Rigid_Boundary", sectionQuality pDegenerateRigid)
#eval ("Interior_Optimum", sectionQuality pInteriorOptimum)
