# Архитектура QiBo Apprentice 3D

## Схема потоков данных

1. **Frontend (`site/src/viewer.ts`, `site/src/qibo_game.ts`)**:
   - Загружает 3D-слои (`skin.glb`, `skeleton.glb`, `organ.glb`) и бандл 80 акупунктурных точек (`site/public/qibo_bundle.json`).
   - Поддерживает 12-канальный тензор состояния `state: Record<Meridian, [Qi, Blood, Heat, Damp]>` и синхронизирует его с `THRESH` от моста.
   - Обновляет материалы органов (`syncOrganGlow`), импульсы меридианов, динамическую левую легенду (`syncLegend`), raycast-тултип по больным органам и ленту диалога (`#qb-text`).
2. **Backend Bridge (`scripts/qibo_bridge.py`, порт `5174`)**:
   - Подключает ядро `UnifiedFibrationEngine` из `~/Projects/thhf-phc-v1` в режиме read-only (`cwd` + `PYTHONPATH`).
   - `GET /api/case?lang=ru|en|zh`: генерирует клинический случай (`ENG.section`), сбрасывает `session_history.log` (`reset=True`) и возвращает начальный срез и пороги `THRESH`.
   - `POST /api/needle`: проверяет анатомическую глубину, применяет воздействие `SE` (`Се-`) или `BU` (`Бу+`) к целевому и парному по Бяо-Ли каналам, обновляет `VitalQi`, проверяет полное очищение поражённых органов и генерирует актуальный комментарий через `ENG.phi4_speech`.
   - `GET /api/report`: возвращает чистый протокол текущего кейса из `session_history.log`.
3. **Автономный режим**:
   - При недоступности порта `:5174` индикатор переключается на `● OFF`, а тренажёр продолжает работу на локальном бандле `qibo_bundle.json`.
