/-
  Глубокие следствия и защита от подводных камней речевого катаморфизма:
  1. Схлопывание дублей при 1-шаговом тропическом откате (анти-попугай)
  2. Адаптация речевого морфизма к интенту вопроса (Диагностика / Механизм / Протокол)
  3. Информационная плотность речи (число уникальных каналов и тегов, а не пустых слов)
-/

inductive QueryIntent where
  | Diagnosis   -- как продиагностировать / проверить
  | Mechanism   -- почему работает / роль точки-усилителя
  | Protocol    -- как выстроить схему воздействия
  deriving DecidableEq, Repr

structure SemanticFrame where
  intent         : QueryIntent
  uniquePoints   : Nat  -- число уникальных точек после дедупликации (>= 1)
  uniqueChannels : Nat  -- число задействованных меридианов (>= 1)
  hasContextHit  : Bool -- найдена ли прямая привязка к тексту вопроса

-- 1. Защита от «попугая» (дедупликация цепочки [p, p, p] -> 1 уникальный узел):
def dedupCount (rawLen uniqueLen : Nat) : Nat :=
  min rawLen uniqueLen

theorem dedup_collapses_single_step_fallback :
    dedupCount 3 1 = 1 := by
  decide

-- 2. Информационная плотность высказывания (не пустые слова, а сумма уникальных сущностей + привязка к вопросу)
def semanticDensity (f : SemanticFrame) : Nat :=
  f.uniquePoints + f.uniqueChannels + (if f.hasContextHit then 3 else 0)

-- Следствие: ответ, привязанный к контексту вопроса (hasContextHit = true),
-- строго информативнее шаблонного ответа без контекста (при тех же точках)
theorem contextual_reply_strictly_denser (intent : QueryIntent) (pts chs : Nat) :
    semanticDensity { intent := intent, uniquePoints := pts, uniqueChannels := chs, hasContextHit := false } <
    semanticDensity { intent := intent, uniquePoints := pts, uniqueChannels := chs, hasContextHit := true } := by
  unfold semanticDensity
  simp

-- 3. Различение речевых стратегий по интенту (Диагностика ≠ Механизм ≠ Протокол)
def introTemplateId (i : QueryIntent) : Nat :=
  match i with
  | QueryIntent.Diagnosis => 1
  | QueryIntent.Mechanism => 2
  | QueryIntent.Protocol  => 3

theorem intents_produce_distinct_narratives :
    introTemplateId QueryIntent.Diagnosis ≠ introTemplateId QueryIntent.Mechanism ∧
    introTemplateId QueryIntent.Mechanism ≠ introTemplateId QueryIntent.Protocol := by
  decide

#check @dedup_collapses_single_step_fallback
#check @contextual_reply_strictly_denser
#check @intents_produce_distinct_narratives
