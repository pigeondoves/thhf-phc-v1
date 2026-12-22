/-
  Теоретико-множественные (ZFC) следствия клинической целевой функции
  в чистом ядре Lean 4 (без внешних зависимостей):
  1. Аксиома выделения (Separation): V = Univ \ D (дополнение летальных исходов)
  2. Монотонное сжатие области применимости при росте числа выявленных смертей
  3. Закон де Моргана для объединения серий испытаний
  4. Аксиома Выбора (Classical.choose) как детерминированный селектор безопасного протокола
-/

def ZSet (α : Type) := α → Prop

def mem {α : Type} (u : α) (S : ZSet α) : Prop := S u
def subset {α : Type} (A B : ZSet α) : Prop := ∀ u, mem u A → mem u B
def union {α : Type} (A B : ZSet α) : ZSet α := fun u => mem u A ∨ mem u B
def inter {α : Type} (A B : ZSet α) : ZSet α := fun u => mem u A ∧ mem u B

-- Безопасная область применимости как теоретико-множественное дополнение летального множества D
def safeDomain {α : Type} (D : ZSet α) : ZSet α :=
  fun u => ¬ mem u D

-- Следствие 1 (Separation & Anti-monotonicity):
-- Расширение множества летальных провалов (D1 ⊆ D2) строго сужает область применимости
theorem zfc_lethal_monotone_contraction {α : Type} (D1 D2 : ZSet α) (h_sub : subset D1 D2) :
    subset (safeDomain D2) (safeDomain D1) := by
  intro u hu h_in_D1
  exact hu (h_sub u h_in_D1)

-- Следствие 2 (Закон де Моргана для двух серий испытаний):
-- Выжить после объединённых испытаний D1 ∪ D2 равносильно выживанию в каждой серии (V1 ∩ V2)
theorem zfc_combined_trials_intersection {α : Type} (D1 D2 : ZSet α) (u : α) :
    mem u (safeDomain (union D1 D2)) ↔ mem u (inter (safeDomain D1) (safeDomain D2)) := by
  unfold mem safeDomain union inter
  constructor
  · intro h
    exact ⟨fun h1 => h (Or.inl h1), fun h2 => h (Or.inr h2)⟩
  · intro ⟨h1, h2⟩ hor
    cases hor with
    | inl a => exact h1 a
    | inr b => exact h2 b

-- Следствие 3 (Axiom of Choice / Classical.choose):
-- Если после отсечения летальных исходов D коридор применимости непуст (∃ u, u ∈ safeDomain D),
-- Аксиома Выбора гарантирует существование селектора оптимального протокола f(D) ∈ safeDomain D
noncomputable def clinicalChoiceSelector {α : Type} (D : ZSet α) (h_nonempty : ∃ u, mem u (safeDomain D)) : α :=
  Classical.choose h_nonempty

theorem zfc_selector_is_safe {α : Type} (D : ZSet α) (h_nonempty : ∃ u, mem u (safeDomain D)) :
    mem (clinicalChoiceSelector D h_nonempty) (safeDomain D) :=
  Classical.choose_spec h_nonempty

#check @zfc_lethal_monotone_contraction
#check @zfc_combined_trials_intersection
#check @zfc_selector_is_safe
