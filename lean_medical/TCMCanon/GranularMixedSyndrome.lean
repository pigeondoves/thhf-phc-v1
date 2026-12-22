/-
  Гранулярная модель смешанного синдрома (Сувэнь: Пустота корня + Избыток ветви):
  Наличие маркера избытка (сильный жар/боль) не должно стирать дефицит корня (усталость/пустота).
-/

structure ChannelSigns where
  hasDeficiency : Bool
  hasExcess     : Bool

-- Независимое вычисление признака смешанного синдрома
def isTrueMixed (root branch : ChannelSigns) : Bool :=
  root.hasDeficiency && branch.hasExcess

theorem excess_marker_does_not_erase_root_deficiency :
    isTrueMixed
      { hasDeficiency := true, hasExcess := false }
      { hasDeficiency := false, hasExcess := true } = true := by
  decide

#check @excess_marker_does_not_erase_root_deficiency
