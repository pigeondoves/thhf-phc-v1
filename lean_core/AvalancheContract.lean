/-
  Формальный контракт синаптической лавины CNB2 и речевого синтеза:
  1. Запрет вырожденного посева (Zero-Seed Fallacy)
  2. Типизированная композиция ответа (Causal Discourse Chain)
-/

inductive NodeRole where
  | Symptom      -- жалоба / проявление (заеды, язвы, подагра)
  | Meridian     -- канал / орган Цзан-Фу (脾 Селезёнка, 胃 Желудок)
  | Acupoint     -- точка воздействия (ST-4, LI-4, SP-6)
  | DiagRule     -- диагностический принцип (три иглы, Дэ-ци)
  | FormulaHerb  -- трава или отвар (не должен подменять диагностику иглой!)
  deriving DecidableEq, Repr

structure CnbNode where
  id   : Nat
  role : NodeRole

-- 1. Инвариант посева: список стартовых нейронов не может быть пустым,
--    и при запросе об акупунктуре/диагностике запрещён старт с FormulaHerb (id=0)
def validSeedSet (isAcuQuery : Bool) (seeds : List CnbNode) : Bool :=
  !seeds.isEmpty &&
  (!isAcuQuery || seeds.all (fun n => n.role != NodeRole.FormulaHerb))

-- Доказываем, что фоллбэк на нулевой рецепт [id=0, FormulaHerb] нарушает контракт
theorem zero_formula_fallback_invalid :
    validSeedSet true [{ id := 0, role := NodeRole.FormulaHerb }] = false := by
  decide

-- Доказываем, что старт с диагностического узла + точки удовлетворяет контракту
theorem diag_seed_valid :
    validSeedSet true [
      { id := 10, role := NodeRole.DiagRule },
      { id := 25, role := NodeRole.Acupoint }
    ] = true := by
  decide

-- 2. Инвариант связной речи (Causal Discourse Chain):
--    Полноценный ответ требует наличия как минимум 3 ролей в траектории:
--    (Орган/Меридиан + Точка/Правило + Физический сдвиг Ци > 0)
structure DiscourseTrace where
  hasMeridian : Bool
  hasAction   : Bool
  qiDropPct   : Nat

def isCoherentReply (d : DiscourseTrace) : Bool :=
  d.hasMeridian && d.hasAction && (d.qiDropPct > 0)

theorem coherent_requires_all_three :
    isCoherentReply { hasMeridian := true, hasAction := true, qiDropPct := 79 } = true ∧
    isCoherentReply { hasMeridian := false, hasAction := true, qiDropPct := 79 } = false := by
  decide

#check @zero_formula_fallback_invalid
#check @diag_seed_valid
#check @coherent_requires_all_three
