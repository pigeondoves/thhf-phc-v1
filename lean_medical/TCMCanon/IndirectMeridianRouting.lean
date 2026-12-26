/-
  Формальная модель косвенной маршрутизации в ТКМ (Цзинфан / У-Син):
  В школе Ни Хайся поражение органа часто лечится через его пару Наружное-Внутреннее
  (например, Печень LR <-> Жёлчный пузырь GB, Селезёнка SP <-> Желудок ST).
  Учёт канонического сопряжения каналов строго расширяет область точного попадания.
-/

inductive Meridian where

  | LU | LI | ST | SP | HT | SI | BL | KI | PC | TE | GB | LR
  deriving DecidableEq, Repr

-- Каноническое сопряжение Наружное-Внутреннее (Бяо-Ли 表里)
def coupledMeridian : Meridian → Meridian
  | Meridian.LU => Meridian.LI
  | Meridian.LI => Meridian.LU
  | Meridian.ST => Meridian.SP
  | Meridian.SP => Meridian.ST
  | Meridian.HT => Meridian.SI
  | Meridian.SI => Meridian.HT
  | Meridian.BL => Meridian.KI
  | Meridian.KI => Meridian.BL
  | Meridian.PC => Meridian.TE
  | Meridian.TE => Meridian.PC
  | Meridian.GB => Meridian.LR
  | Meridian.LR => Meridian.GB

-- Прямое попадание vs Попадание с учётом сопряжения Бяо-Ли
def isDirectHit (pred target : Meridian) : Bool :=
  pred == target

def isBiaoLiHit (pred target : Meridian) : Bool :=
  pred == target || pred == coupledMeridian target

-- Теорема 1: Инволютивность сопряжения Бяо-Ли (пара пары = исходный меридиан)
theorem biao_li_is_involution (m : Meridian) :
    coupledMeridian (coupledMeridian m) = m := by
  cases m <;> rfl

-- Теорема 2: Любое прямое попадание является попаданием Бяо-Ли (строгое расширение)
theorem biao_li_subsumes_direct (pred target : Meridian)
    (h : isDirectHit pred target = true) :
    isBiaoLiHit pred target = true := by
  unfold isDirectHit isBiaoLiHit at *
  simp [h]

-- Теорема 3: Если предсказана пара Бяо-Ли (например, LR для GB), прямое попадание false, а Бяо-Ли true
theorem coupled_pair_rescues_indirect_treatment :
    isDirectHit Meridian.LR Meridian.GB = false ∧
    isBiaoLiHit Meridian.LR Meridian.GB = true := by
  decide

#check @biao_li_is_involution
#check @biao_li_subsumes_direct
#check @coupled_pair_rescues_indirect_treatment
