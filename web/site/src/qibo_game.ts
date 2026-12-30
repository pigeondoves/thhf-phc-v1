import { QIBO_DICT, type UiLang } from './qibo_i18n';
import * as THREE from 'three';

type Mer = 'LU'|'LI'|'ST'|'SP'|'HT'|'SI'|'BL'|'KI'|'PC'|'TE'|'GB'|'LR';
const MERS: Mer[] = ['LU','LI','ST','SP','HT','SI','BL','KI','PC','TE','GB','LR'];
const ORGAN_RE: Record<Mer, RegExp> = {
  LU: /lung|bronch|trachea/i, LI: /colon|caecum|cecum|appendix|rectum/i,
  ST: /stomach|gastr/i, SP: /spleen|pancrea/i,
  HT: /heart|myocard|atrium|ventric/i, SI: /duoden|jejun|ileum|small_intest/i,
  BL: /bladder|ureter/i, KI: /kidney|renal|adrenal/i,
  PC: /pericard/i, TE: /diaphragm|omentum|mesenter/i,
  GB: /gallbladder|biliary|cystic_duct/i, LR: /liver|hepat/i,
};

export function initQiBoGame(viewer: any, explorer: any) {
  let lang: 'ru'|'en'|'zh' = 'ru';
  let vital = 480;
  let thSyn = 0.35, thDef = -0.22;
  let selectedPt: any = null;
  let srvReport = '';
  const state: Record<Mer, [number,number,number,number]> = {} as any;
  MERS.forEach(m => state[m] = [0, 0, 0, 0]);

  const organMeshes: Record<Mer, any[]> = {} as any;
  const extraOrganMeshes: any[] = [];
  MERS.forEach(m => organMeshes[m] = []);
  const bindOrgans = () => {
    const grp = viewer?.body?.layers?.get?.('organ')?.group;
    if (!grp) return;
    grp.traverse((o: any) => {
      if (!o.isMesh || o.userData?._qb) return;
      o.userData._qb = true;
      const nm = `${o.name} ${o.parent?.name || ''}`;
      let matched = false;
      for (const m of MERS) {
        if (ORGAN_RE[m].test(nm)) {
          o.material = o.material.clone();
          organMeshes[m].push(o);
          matched = true;
        }
      }
      if (!matched) {
        o.visible = false;
        extraOrganMeshes.push(o);
      }
    });
  };

  const syncOrganGlow = () => {
    bindOrgans();
    extraOrganMeshes.forEach(o => { o.visible = false; });
    const baseCol = new THREE.Color(0x64748b);
    const cHeat = new THREE.Color(0xff2424);
    const cStasis = new THREE.Color(0xbe123c);
    const cDamp = new THREE.Color(0x0284c7);
    const cDef = new THREE.Color(0xf59e0b);

    for (const m of MERS) {
      const [qi, bl, ht, dm] = state[m];
      const wHt = Math.pow(Math.min(1, Math.max(0, ht)), 1.35);
      const wBl = Math.pow(Math.min(1, Math.max(0, bl)), 1.35);
      const wDm = Math.pow(Math.min(1, Math.max(0, dm)), 1.35);
      const wDf = Math.pow(Math.min(1, Math.max(0, Math.max(-qi, -bl))), 1.35);
      const wSum = wHt + wBl + wDm + wDf;
      const sev = Math.min(1, Math.sqrt(wHt * wHt + wBl * wBl + wDm * wDm + wDf * wDf));

      const mixCol = baseCol.clone();
      if (wSum > 0.001) {
        const r = (cHeat.r * wHt + cStasis.r * wBl + cDamp.r * wDm + cDef.r * wDf) / wSum;
        const g = (cHeat.g * wHt + cStasis.g * wBl + cDamp.g * wDm + cDef.g * wDf) / wSum;
        const b = (cHeat.b * wHt + cStasis.b * wBl + cDamp.b * wDm + cDef.b * wDf) / wSum;
        mixCol.lerp(new THREE.Color(r, g, b), sev);
      }

      const active = sev > 0.08;
      for (const mesh of organMeshes[m]) {
        mesh.visible = active;
        const mat = mesh.material;
        if (!mat || !active) continue;
        mat.transparent = true;
        mat.opacity = 0.25 + 0.70 * sev;
        mat.depthWrite = sev > 0.35;
        mat.depthTest = sev <= 0.35;
        mat.toneMapped = sev <= 0.25;
        mat.color?.copy(mixCol);
        mat.emissive?.copy(mixCol);
        mat.emissiveIntensity = 1.85 * sev;
      }
    }
  };

  let trainMode: 'study' | 'exam' = 'study';
  let channelFilter: 'sick' | 'cascade' | 'all' = 'cascade';
  let skinOpacity = 0.08;

  const ui = document.createElement('div');
  ui.id = 'qibo-hud';
  ui.innerHTML = `
    <style>
      html, body { margin:0 !important; padding:0 !important; width:100vw !important; height:100vh !important; overflow:hidden !important; }
      #panel, #topbar, .panel, header.chrome, #search-wrap, main > section:not(#explore), footer.footer, .skip { display:none !important; }
      #explore { position:fixed !important; inset:0 !important; width:100vw !important; height:100vh !important; margin:0 !important; padding:0 !important; }
      #stage, #gl { position:fixed !important; inset:0 !important; width:100vw !important; height:100vh !important; }
      #qibo-hud { font-family:ui-monospace,Menlo,monospace; font-size:12px; color:#e6edf3; }
      #qb-topbar {
        position:fixed; top:12px; left:12px; right:364px; height:40px;
        background:rgba(13,17,23,0.92); border:1px solid #30363d; border-radius:10px;
        padding:0 12px; display:flex; align-items:center; justify-content:space-between; gap:8px;
        z-index:9998; backdrop-filter:blur(8px);
      }
      .qb-tb-grp { display:flex; align-items:center; gap:6px; min-width:0; }
      .qb-pill { background:#090c10; border:1px solid #21262d; padding:3px 8px; border-radius:6px; font-size:11px; white-space:nowrap; }
      .qb-btn {
        background:#21262d; color:#c9d1d9; border:1px solid #30363d; border-radius:6px;
        padding:5px 10px; font-family:inherit; font-size:11px; font-weight:bold; cursor:pointer;
        white-space:nowrap; width:auto;
      }
      .qb-btn:hover { background:#30363d; color:#fff; }
      .qb-btn.primary { background:#238636; border-color:#2ea043; color:#fff; }
      .qb-btn.accent { background:#1f6feb; border-color:#388bfd; color:#fff; }
      @keyframes qbPulseBeacon {
  0%, 100% { box-shadow: 0 0 0 0 rgba(88, 166, 255, 0.85); border-color: #58a6ff; }
  50% { box-shadow: 0 0 14px 4px rgba(88, 166, 255, 0.45); border-color: #79c0ff; }
}
.qb-beacon-card { animation: qbPulseBeacon 1.4s infinite; }
#qb-dock {
        position:fixed; top:12px; right:12px; width:340px; max-height:calc(100vh - 24px);
        background:rgba(13,17,23,0.95); border:1px solid #30363d; border-radius:10px;
        padding:12px; display:flex; flex-direction:column; gap:8px; z-index:9999; overflow-y:auto;
      }
      .qb-sec-title { font-size:11px; color:#8b949e; text-transform:uppercase; letter-spacing:0.5px; display:flex; justify-content:space-between; }
      .qb-box {
        background:#090c10; border-left:3px solid #d29922; padding:8px; line-height:1.45;
        font-size:12px; color:#f0f6fc; white-space:pre-wrap; word-break:break-word; max-height:165px; overflow-y:auto;
      }
      .qb-prev {
        background:#0d1520; border:1px solid #1f6feb; padding:7px 8px; border-radius:6px;
        font-size:11px; color:#79c0ff; white-space:pre-wrap; word-break:break-word;
      }
      .qb-field {
        width:100%; max-width:100%; box-sizing:border-box; background:#0d1117; color:#c9d1d9;
        border:1px solid #30363d; padding:6px 8px; border-radius:6px; font-family:inherit; font-size:12px;
      }
      .qb-row { display:flex; gap:6px; align-items:center; }
      #qb-log {
        background:#090c10; border:1px solid #21262d; padding:7px; border-radius:6px;
        max-height:125px; overflow-y:auto; font-size:11px; white-space:pre-wrap; word-break:break-word;
      }
      .qb-backdrop {
        position:fixed; inset:0; background:rgba(1,4,9,0.75); backdrop-filter:blur(4px);
        display:none; align-items:center; justify-content:center; z-index:10050; padding:20px;
      }
      .qb-backdrop.open { display:flex; }
      .qb-modal {
        width:min(680px, 92vw); max-height:86vh; background:#0d1117; border:1px solid #30363d;
        border-radius:12px; padding:16px; display:flex; flex-direction:column; gap:12px;
        box-shadow:0 16px 48px rgba(0,0,0,0.65); overflow-y:auto;
      }
      .qb-modal-hdr { display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #21262d; padding-bottom:8px; }
      .qb-modal-hdr h4 { margin:0; font-size:14px; color:#58a6ff; }
      .qb-sheet {
        background:#090c10; border:1px solid #21262d; border-radius:8px; padding:12px;
        line-height:1.5; font-size:12px; color:#e6edf3; white-space:pre-wrap; word-break:break-word;
        max-height:360px; overflow-y:auto;
      }
      .qb-grid2 { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
      .qb-modal.reader { width:min(860px, 94vw); font-size:14px; line-height:1.65; }
      .qb-sec-badge { background:#161b22; border:1px solid #30363d; padding:4px 8px; border-radius:6px; font-weight:bold; color:#3fb950; margin-bottom:6px; }
      .qb-sec-badge.warn { border-color:#f85149; color:#ff7b72; background:rgba(248,81,73,0.1); }
      .qb-mer-list { display:flex; flex-direction:column; gap:4px; margin:6px 0; }
      .qb-mer-item { background:#0d1117; border:1px solid #21262d; border-radius:5px; padding:4px 7px; }
      .qb-mech { border-left:2px solid #58a6ff; padding-left:8px; color:#c9d1d9; margin:6px 0; }
      .qb-steps { display:flex; flex-direction:column; gap:4px; margin:6px 0; }
      .qb-step-row { background:rgba(56,139,253,0.06); border-radius:4px; padding:4px 7px; }
      .qb-canon { background:#06080c; border:1px dashed #30363d; border-radius:6px; padding:7px 9px; color:#8b949e; font-size:0.92em; margin-top:6px; }
      .c-heat { color:#ff7b72; font-weight:bold; }
      .c-def  { color:#e3b341; font-weight:bold; }
      .c-damp { color:#58a6ff; font-weight:bold; }
      .c-ok   { color:#3fb950; font-weight:bold; }
    
  .qb-lang-dock { position:fixed; top:52px; left:14px; display:inline-flex; align-items:center; flex-direction:row; background:rgba(22,27,34,.94); backdrop-filter:blur(8px); border:1px solid #388bfd; border-radius:999px; padding:3px 5px; gap:5px; box-shadow:0 4px 16px rgba(0,0,0,.45); z-index:950; }
  .qb-lang-trigger { display:inline-flex; align-items:center; gap:6px; background:#1f2937; border:none; color:#f0f6fc; font-size:13px; font-weight:700; padding:4px 10px; border-radius:999px; cursor:pointer; }
  .qb-lang-trigger:hover { background:#2d3748; }
  .qb-lang-tray { display:none; align-items:center; gap:5px; padding-right:3px; }
  .qb-lang-dock.open .qb-lang-tray, .qb-lang-dock:hover .qb-lang-tray { display:inline-flex; }
  .qb-flag-btn { display:inline-flex; align-items:center; gap:5px; border:1px solid #30363d; background:#0d1117; color:#e6edf3; border-radius:999px; padding:4px 9px; font-size:12px; font-weight:700; cursor:pointer; transition:all .15s; white-space:nowrap; }
  .qb-flag-btn:hover { border-color:#58a6ff; background:#161b22; color:#fff; }
  .qb-flag-btn.active { border-color:#3fb950; background:rgba(46,160,67,.3); color:#fff; }
  .qb-flag-svg { width:19px; height:13px; border-radius:2px; display:inline-block; flex-shrink:0; box-shadow:0 0 0 1px rgba(255,255,255,.45); background:#1e293b; }
</style>
    <div id="qb-topbar">
      <div class="qb-tb-grp">
        <span style="font-weight:bold;color:#58a6ff;">岐伯 · THHF</span>
        <span id="qb-conn" class="qb-pill" style="color:#8b949e;">● OFF</span>
        <div id="qb-lang-dock" class="qb-lang-dock" title="Language / Язык / 语言">
          <button id="qb-lang-trigger" type="button" class="qb-lang-trigger">
            <span style="font-size:13px;line-height:1;">🌐</span>
            <span id="qb-lang-lbl">RU</span>
          </button>
          <div class="qb-lang-tray">
            <button type="button" class="qb-flag-btn active" data-set-lang="ru" title="Русский">
              <svg class="qb-flag-svg" viewBox="0 0 30 20"><rect width="30" height="6.8" y="0" fill="#FFFFFF"/><rect width="30" height="6.6" y="6.7" fill="#0039A6"/><rect width="30" height="6.8" y="13.2" fill="#D52B1E"/><rect x="0.5" y="0.5" width="29" height="19" fill="none" stroke="rgba(255,255,255,0.55)" stroke-width="1"/></svg>
              <span>RU</span>
            </button>
            <button type="button" class="qb-flag-btn" data-set-lang="en" title="English">
              <svg class="qb-flag-svg" viewBox="0 0 60 30"><rect width="60" height="30" fill="#012169"/><path d="M0,0 L60,30 M60,0 L0,30" stroke="#fff" stroke-width="6"/><path d="M30,0 v30 M0,15 h60" stroke="#fff" stroke-width="10"/><path d="M30,0 v30 M0,15 h60" stroke="#C8102E" stroke-width="6"/></svg>
              <span>EN</span>
            </button>
            <button type="button" class="qb-flag-btn" data-set-lang="zh" title="中文">
              <svg class="qb-flag-svg" viewBox="0 0 30 20"><rect width="30" height="20" fill="#DE2910"/><polygon points="5,2 6.2,5.6 2.2,3.4 7.8,3.4 3.8,5.6" fill="#FFDE00"/><circle cx="10" cy="2" r="0.8" fill="#FFDE00"/><circle cx="12" cy="4" r="0.8" fill="#FFDE00"/><circle cx="12" cy="7" r="0.8" fill="#FFDE00"/><circle cx="10" cy="9" r="0.8" fill="#FFDE00"/></svg>
              <span>中文</span>
            </button>
          </div>
        </div>
        <span id="qb-vital" class="qb-pill" style="color:#3fb950;">Vital: 480</span>
        <span id="qb-mode-badge" class="qb-pill" style="color:#d29922;" data-i18n="study">Учебный</span>
      </div>
      <div class="qb-tb-grp">
        <button id="qb-vfront" class="qb-btn" data-i18n="front">Перед</button>
        <button id="qb-vback" class="qb-btn" data-i18n="back">Спина</button>
        <button id="qb-vleft" class="qb-btn" data-i18n="left">Лево</button>
        <button id="qb-vright" class="qb-btn" data-i18n="right">Право</button>
        <button id="qb-open-card" class="qb-btn accent" data-i18n="cardBtn">📋 Карточка</button>
        <button id="qb-open-set" class="qb-btn" data-i18n="setBtn">⚙ Настройки</button>
        <button id="qb-next" class="qb-btn" data-i18n="newCaseBtn">🔄 Новый кейс</button>
      </div>
    </div>

    <div id="qb-dock" translate="no">
      <div id="qb-dock-probe" style="display:none;flex-direction:column;gap:8px;">
        <div class="qb-sec-title" style="align-items:center;">
          <span style="color:#58a6ff;font-weight:bold;">🧭 ДИАГНОСТИЧЕСКОЕ ЗОНДИРОВАНИЕ</span>
          <button id="qb-probe-exit" type="button" class="qb-btn" style="padding:2px 7px;font-size:10px;">🚪 В лечение</button>
        </div>
        <div id="qb-probe-pt-card" class="qb-box qb-beacon-card" style="border:1px solid #388bfd;background:#0d1522;padding:8px;"></div>
        <div class="qb-sec-title"><span>Ожидаемое явление / отклик (кластер БД)</span></div>
        <div id="qb-probe-question" class="qb-box" style="font-size:12px;line-height:1.45;color:#e6edf3;background:#090c10;"></div>
        <div class="qb-sec-title"><span>Степень выраженности у пациента</span></div>
        <div id="qb-probe-grades" style="display:grid;grid-template-columns:1fr 1fr;gap:6px;"></div>
        <div id="qb-probe-log" style="font-size:11px;color:#8b949e;max-height:130px;overflow-y:auto;border-top:1px solid #21262d;padding-top:6px;"></div>
      </div>
      <div class="qb-sec-title" style="align-items:center;">
        <span data-i18n="clinTask">Клиническая задача</span>
        <span style="display:flex;gap:6px;align-items:center;">
          <span id="qb-pat-badge" style="color:#58a6ff;">пациент: общий</span>
          <button id="qb-expand-txt" class="qb-btn" style="padding:2px 6px;font-size:10px;" data-i18n="expandBtn">⛶ Развернуть</button>
        </span>
      </div>
      <div class="qb-row">
        <div style="display:flex;gap:6px;align-items:center;"><input id="qb-query" class="qb-field" style="flex:1;" type="text" data-i18n-ph="queryPh" placeholder="Жалоба (подагра, язвы...)"><button id="qb-open-anam" type="button" class="qb-btn" data-i18n="mapBtn" style="padding:6px 9px;white-space:nowrap;">🩺 Карта</button><button id="qb-direct-probe" type="button" class="qb-btn" style="padding:6px 9px;white-space:nowrap;background:#1f6feb;border-color:#388bfd;color:#fff;" title="Диагностическое зондирование с пустого человека">🧭 Зонд</button></div>
        <button id="qb-ask" class="qb-btn" data-i18n="askBtn">Задать</button>
      </div>
      <div class="qb-box" id="qb-text">Ожидание расслоения от ядра...</div>

      <div class="qb-sec-title" style="border-top:1px solid #21262d;padding-top:6px;">
        <span data-i18n="needleCtrl">Манипуляция иглой</span>
        
      </div>
      <div class="qb-row">
        <input id="qb-pt-search" class="qb-field" type="text" data-i18n-ph="ptPh" placeholder="Код/пиньинь (ST36, LR3, zusanli)">
        <button id="qb-pt-find" class="qb-btn" data-i18n="findBtn">Найти</button>
      </div>
      <div id="qb-pt-matches" style="display:none;flex-wrap:wrap;gap:4px;margin-top:4px;"></div>
      <div>
        <div><span data-i18n="ptLbl">Точка:</span> <b id="qb-pt" style="color:#3fb950;" data-i18n="ptHint">Кликните по 3D или введите код</b></div>
        <div style="color:#8b949e;font-size:11px;" id="qb-bone" data-i18n="boneEmpty">Кость: —</div>
      </div>
      <div id="qb-preview" class="qb-prev" data-i18n="deqiWait">Выберите точку на теле для прогноза пробы Дэ-ци</div>

      <div class="qb-row">
        <select id="qb-mode" class="qb-field" style="width:48%;">
          <option value="probe" data-i18n="modeProbe">🔍 Проба (Дэ-ци)</option>
          <option value="treat" data-i18n="modeTreat">⚡ Лечение (Укол)</option>
        </select>
        <select id="qb-pol" class="qb-field" style="width:52%;">
          <option value="SE" data-i18n="polSe">Се- (Дренаж)</option>
          <option value="BU" data-i18n="polBu">Бу+ (Тонизация)</option>
        </select>
      </div>

      <div>
        <div class="qb-sec-title"><span data-i18n="depthLbl">Глубина введения</span><b id="qb-dval" style="color:#e6edf3;">6.0 мм</b></div>
        <input type="range" id="qb-depth" min="1" max="35" step="0.5" value="6" style="width:100%;margin:4px 0;">
      </div>

      <button id="qb-insert" class="qb-btn primary" style="width:100%;padding:8px;" data-i18n="execBtn">Выполнить укол</button>
      <div id="qb-save-tensor-wrap" style="display:none;position:relative;margin-top:6px;">
        <button type="button" id="qb-save-tensor" class="qb-btn" style="width:100%;padding:7px;border-color:#3fb950;color:#3fb950;background:rgba(63,185,80,0.08);" title="Фиксирует изменённый после укола 12×4 тензор органов в карточке пациента, чтобы следующий зонд и расчёты опирались на новое состояние.">💾 Сохранить в модель</button>
        <div id="qb-save-tensor-tip" style="display:none;margin-top:5px;padding:7px 9px;border-radius:6px;background:#161b22;border:1px solid #30363d;color:#c9d1d9;font-size:10.5px;line-height:1.4;box-shadow:0 6px 18px rgba(0,0,0,0.45);">
          <b style="color:#58a6ff;">Зачем эта кнопка?</b><br>
          После лечебного укола векторы <b>Ци, Крови, Жара и Сырости</b> в 12 меридианах сдвинулись в памяти симулятора.<br>
          Нажмите <b>«Сохранить в модель»</b>, чтобы записать этот новый 12×4 тензор в карточку пациента — тогда следующий <b>«🧭 Зонд»</b> и дальнейшие рекомендации Ци Бо будут учитывать уже пролеченную картину органов.
        </div>
      </div>
      <div id="qb-log"></div>
    </div>

    <div id="qb-modal-reader" translate="no" class="qb-backdrop">
      <div class="qb-modal reader">
        <div class="qb-modal-hdr">
          <h4 data-i18n="readerTitle">📖 Клинический разбор и каноническое обоснование</h4>
          <button id="qb-close-reader" class="qb-btn" data-i18n="closeBtn">✕ Свернуть (Esc)</button>
        </div>
        <div id="qb-reader-body" class="qb-sheet" style="max-height:70vh;font-size:14px;line-height:1.65;"></div>
      </div>
    </div>

    <div id="qb-modal-card" class="qb-backdrop">
      <div class="qb-modal">
        <div class="qb-modal-hdr">
          <h4 data-i18n="cardTitle">📋 Карточка пациента, У-Син и История Anamnesis</h4>
          <button id="qb-close-card" class="qb-btn" data-i18n="closeBtn">✕ Закрыть (Esc)</button>
        </div>
        <div class="qb-grid2">
          <div>
            <div id="qb-wx" style="font-size:11px;color:#79c0ff;margin-bottom:6px;">У-Син: —</div>
            <svg id="qb-star" viewBox="0 0 120 115" style="width:100%;height:110px;background:#090c10;border:1px solid #21262d;border-radius:6px;"></svg>
          </div>
          <div style="display:flex;flex-direction:column;justify-content:space-between;background:#090c10;border:1px solid #21262d;border-radius:6px;padding:10px;font-size:11px;">
            <div><b data-i18n="legTitle">Легенда 4 потоков на 3D:</b></div>
            <div data-i18n="legQi">▲ Ци — проводимость канала</div>
            <div data-i18n="legBlood">▲ Кровь — пульсация = застой</div>
            <div data-i18n="legHeat">▲ Жар — ускоренный поток</div>
            <div data-i18n="legDamp">▲ Сырость — вязкое замедление</div>
          </div>
        </div>
        <div class="qb-sec-title"><span data-i18n="protoTitle">Полный диагностический протокол и история сеанса</span></div>
        <div id="qb-card-body" class="qb-sheet">Загрузка истории...</div>
        <div class="qb-row" style="justify-content:flex-end;">
          <button id="qb-copy-rep" class="qb-btn accent" data-i18n="copyBtn">Скопировать отчёт</button>
        </div>
      </div>
    </div>

    <div id="qb-modal-anamnesis" class="qb-backdrop">
      <div class="qb-modal" style="width:min(820px, 95vw);">
        <div class="qb-modal-hdr">
          <h4 data-i18n="anamTitle">🩺 Картотека пациентов и Китайский осмотр (Сы Чжэнь · 四诊)</h4>
          <button id="qb-close-anam" class="qb-btn" data-i18n="closeBtn">✕ Закрыть (Esc)</button>
        </div>
        <div style="display:grid;grid-template-columns:230px 1fr;gap:12px;align-items:start;">
          <div style="background:#090c10;border:1px solid #21262d;border-radius:6px;padding:8px;display:flex;flex-direction:column;gap:6px;">
            <div class="qb-sec-title"><span data-i18n="savedCardsLbl">Сохранённые карты</span><span style="display:flex;gap:4px;"><button id="qb-anam-probe" type="button" class="qb-btn" style="padding:2px 6px;font-size:10px;background:#1f6feb;border-color:#388bfd;color:#fff;">🧭 Зонд</button><button id="qb-anam-new" class="qb-btn" data-i18n="newCardBtn" style="padding:2px 6px;font-size:10px;">+ Новый</button></span></div>
            <div id="qb-pat-list" style="max-height:360px;overflow-y:auto;display:flex;flex-direction:column;gap:5px;font-size:11px;">Загрузка...</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;">
            <div class="qb-row">
              <div style="flex:1;">
                <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamNameLbl">Имя / ID пациента (пусто = общий)</span></div>
                <input id="qb-anam-name" class="qb-field" type="text" data-i18n-ph="anamNamePh" placeholder="Например: Борис, Иван, patient_010">
              </div>
              <div style="width:150px;">
                <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamSideLbl">Сторона очага</span></div>
                <select id="qb-anam-side" class="qb-field">
                  <option value="neutral" data-i18n="sideNeutral">Двусторонний</option>
                  <option value="left" data-i18n="sideLeft">Слева (左)</option>
                  <option value="right" data-i18n="sideRight">Справа (右)</option>
                </select>
              </div>
            </div>
            <div>
              <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamCompLbl">Основные жалобы (минимум для расчёта)</span></div>
              <textarea id="qb-anam-comp" class="qb-field" rows="2" style="resize:vertical;font-family:inherit;" data-i18n-ph="anamCompPh" placeholder="Опишите жалобы или выберите шаблон ниже..."></textarea>
              <div id="qb-anam-chips" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:5px;"></div>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <div>
                <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamTongueLbl">Осмотр языка (舌象 · опционально)</span></div>
                <input id="qb-anam-tongue" class="qb-field" type="text" data-i18n-ph="anamTonguePh" placeholder="красный, жёлтый жирный налёт...">
              </div>
              <div>
                <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamPulseLbl">Пульс (脉象 · опционально)</span></div>
                <input id="qb-anam-pulse" class="qb-field" type="text" data-i18n-ph="anamPulsePh" placeholder="струнный, частый, скользкий...">
              </div>
              <div>
                <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamThermoLbl">Холод / Жар / Пот (寒热汗)</span></div>
                <input id="qb-anam-thermo" class="qb-field" type="text" data-i18n-ph="anamThermoPh" placeholder="зябкость, ночной пот, приливы...">
              </div>
              <div>
                <div class="qb-sec-title" style="margin-bottom:3px;"><span data-i18n="anamSleepLbl">Сон / Стул / Аппетит (二便饮食)</span></div>
                <input id="qb-anam-sleep" class="qb-field" type="text" data-i18n-ph="anamSleepPh" placeholder="бессонница, горечь, тяжесть после еды...">
              </div>
            </div>
            <label style="display:flex;align-items:center;gap:6px;font-size:11px;color:#8b949e;cursor:pointer;">
              <input id="qb-anam-bmi" type="checkbox"> <span data-i18n="anamBmiLbl">Повышенный ИМТ (учитывать поправку глубины BMI-SAT)</span>
            </label>
            <div class="qb-row" style="justify-content:flex-end;margin-top:4px;">
              <button id="qb-anam-submit" class="qb-btn primary" data-i18n="anamSaveBtn" style="padding:8px 14px;">💾 Сохранить карту и рассчитать кейс</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div id="qb-modal-settings" class="qb-backdrop">
      <div class="qb-modal" style="width:min(460px, 92vw);">
        <div class="qb-modal-hdr">
          <h4 data-i18n="setTitle">⚙ Настройки тренажёра и визуализации</h4>
          <button id="qb-close-set" class="qb-btn" data-i18n="closeBtn">✕ Закрыть (Esc)</button>
        </div>
        <div>
          <div class="qb-sec-title" style="margin-bottom:4px;"><span data-i18n="trainModeLbl">Режим тренажёра</span></div>
          <select id="qb-train-mode" class="qb-field">
            <option value="study" data-i18n="optStudy">Учебный (подсветка поражённых органов и потоков)</option>
            <option value="exam" data-i18n="optExam">Экзамен (органы и каналы скрыты — по жалобе и Дэ-ци)</option>
          </select>
        </div>
        <div>
          <div class="qb-sec-title" style="margin-bottom:4px;"><span data-i18n="patProfLbl">Профиль пациента (Anamnesis)</span></div>
          <input id="qb-patient" class="qb-field" type="text" data-i18n-ph="patProfPh" placeholder="boris, жека, вася (пусто = общий)">
        </div>
        <div>
          <div class="qb-sec-title" style="margin-bottom:4px;"><span data-i18n="chanFiltLbl">Фильтр меридианов на 3D</span></div>
          <select id="qb-chan-filter" class="qb-field">
            <option value="cascade" data-i18n="optCascade">Поражённые + каскад У-Син</option>
            <option value="sick" data-i18n="optSick">Только ядро дисбаланса</option>
            <option value="all" data-i18n="optAll">Все 12 каналов</option>
          </select>
        </div>
        <div>
          <div class="qb-sec-title" style="margin-bottom:4px;"><span data-i18n="skinOpLbl">Прозрачность кожного покрова</span><b id="qb-skin-val">8%</b></div>
          <input type="range" id="qb-skin-range" min="0" max="100" step="2" value="8" style="width:100%;">
        </div>
        <div>
          <div class="qb-sec-title" style="margin-bottom:4px;"><span data-i18n="langLbl">Язык разбора модели</span></div>
          <select id="qb-lang-sel" class="qb-field">
            <option value="ru">Русский (RU)</option>
            <option value="en">English (EN)</option>
            <option value="zh">中文 (ZH)</option>
          </select>
        </div>
        <button id="qb-apply-set" class="qb-btn primary" style="width:100%;padding:8px;" data-i18n="applySetBtn">Применить настройки</button>
      </div>
    </div>
  `;
  document.body.appendChild(ui);
  let lastClinicalRaw = '';
  const colorizeTokens = (s: string) => {
    const esc = s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    return esc
      .replace(/(\([Сс]е-\)|\(Se-\)|\(泻法\)|застой Крови|скопление Жара|Heat accumulation|Blood stasis|血瘀|热盛|SafeDepthClamping)/g, '<span class="c-heat">$1</span>')
      .replace(/(\([Бб]у\+\)|\(Bu\+\)|\(补法\)|дефицит Ци|Qi deficiency|气虚|Чжи-Бин Цю-Бэнь)/g, '<span class="c-def">$1</span>')
      .replace(/(накопление Сырости и Флегмы|Dampness and Phlegm accumulation|痰湿阻滞|Цзы-У Лю-Чжу|Сувэнь[^<.,)]*)/g, '<span class="c-damp">$1</span>')
      .replace(/(\b(?:LU|LI|ST|SP|HT|SI|BL|KI|PC|TE|GB|LR)\d{0,2}\b)/g, '<span class="c-ok">$1</span>');
  };

  const renderClinicalHTML = (raw: string) => {
    if (!raw) return '';
    const lines = raw.split(/\n+/).map(l => l.trim()).filter(Boolean);
    const out: string[] = [];
    for (const ln of lines) {
      if (ln.startsWith('===') || ln.startsWith('[RU') || ln.startsWith('[EN') || ln.startsWith('[ZH') || ln.startsWith('🔍') || ln.startsWith('OK ')) {
        const isWarn = /SafeDepthClamping|Слабый отклик|Критич|ошибка/i.test(ln);
        out.push(`<div class="qb-sec-badge${isWarn ? ' warn' : ''}">${colorizeTokens(ln)}</div>`);
      } else if (/^(Жалоба:|Complaint:|主诉：)/.test(ln)) {
        out.push(`<div style="background:rgba(210,153,34,0.12);border-left:3px solid #d29922;padding:5px 8px;border-radius:4px;margin:4px 0;color:#f0f6fc;"><b>${colorizeTokens(ln)}</b></div>`);
      } else if (/^(Исходная картина дисбаланса:|Initial imbalance pattern:|初始病机辨证：)/.test(ln)) {
        const idx = ln.search(/[:：]/);
        const head = ln.slice(0, idx + 1);
        const items = ln.slice(idx + 1).split(/[;；]/).map(x => x.trim()).filter(Boolean);
        out.push(`<div style="font-weight:bold;color:#e6edf3;margin-top:4px;">${colorizeTokens(head)}</div><div class="qb-mer-list">${items.map(it => `<div class="qb-mer-item">• ${colorizeTokens(it)}</div>`).join('')}</div>`);
      } else if (/^(На 1-м шаге|Step 1:|第1步：)/.test(ln)) {
        const steps = ln.split(/(?=На \d+-м шаге|Step \d+:|第\d+步：)/).map(x => x.trim()).filter(Boolean);
        out.push(`<div class="qb-steps">${steps.map(st => `<div class="qb-step-row">${colorizeTokens(st)}</div>`).join('')}</div>`);
            } else if (/^(\[CANON_DIAG\]|\[Каноническая опора диагностики\])/.test(ln)) {
        const idxColon = ln.search(/[:：]/);
        const body = idxColon > 0 ? ln.slice(idxColon + 1).trim() : ln;
        const isOpen = ' open';
        const D0 = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru; const tag = trainMode === 'exam' ? D0.examBaseTag : '';
        out.push(`<details class="qb-canon qb-canon-diag"${isOpen}><summary style="cursor:pointer;font-weight:bold;color:#79c0ff;user-select:none;">${D0.canonDiagTitle}${tag}</summary><div style="margin-top:5px;">${colorizeTokens(body)}</div></details>`);
      } else if (/^(\[CANON_TREAT\]|\[Каноническая опора лечения\]|Опора и разбор|Canon & Clinical Commentary|典籍与医家按语|Каноническая опора|Каноническое обоснование|Canonical support|Canonical justification|经典依据|经典理论依据)/.test(ln)) {
        if (trainMode === 'exam' && !ln.includes('В итоге') && !lastClinicalRaw.includes('ПОСЛЕ УКОЛА') && !lastClinicalRaw.includes('Дэ-ци')) continue;
        const idxColon = ln.search(/[:：]/);
        const rawHead = idxColon > 0 ? ln.slice(0, idxColon).replace(/^\[|\]$/g, '').trim() : '';
        const mParen = rawHead.match(/\((.+)\)$/);
        const attrib = mParen ? ` · ${mParen[1]}` : '';
        const body = idxColon > 0 ? ln.slice(idxColon + 1).trim() : ln;
        const D0 = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru;
        out.push(`<details class="qb-canon qb-canon-treat" open><summary style="cursor:pointer;font-weight:bold;color:#3fb950;user-select:none;">${D0.canonTreatTitle}${attrib} <span style="font-weight:normal;color:#8b949e;font-size:10px;">${D0.studyOptTag}</span></summary><div style="margin-top:5px;">${colorizeTokens(body)}</div></details>`);
      } else if (ln.startsWith('───')) {
        out.push('<hr style="border:0;border-top:1px solid #21262d;margin:8px 0;">');
      } else {
        out.push(`<div class="qb-mech">${colorizeTokens(ln)}</div>`);
      }
    }
    return out.join('');
  };

  const setClinicalText = (raw: string) => {
    lastClinicalRaw = raw || '';
    const html = renderClinicalHTML(lastClinicalRaw);
    const box = document.getElementById('qb-text');
    if (box) box.innerHTML = html;
    const rdr = document.getElementById('qb-reader-body');
    if (rdr) rdr.innerHTML = html;
  };

  const applyUiLocale = () => {
    const D = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru;
    document.documentElement.lang = lang;
    document.title = D.pageTitle; const dv = document.getElementById('qb-dval'); const ds = document.getElementById('qb-depth') as HTMLInputElement | null; if (dv && ds) dv.textContent = `${ds.value} ${D.mmUnit}`; (window as any).__renderAnamChips?.(); document.querySelectorAll<HTMLButtonElement>('#qb-lang-dock [data-set-lang]').forEach((b) => b.classList.toggle('active', b.dataset.setLang === lang)); const ll = document.getElementById('qb-lang-lbl'); if (ll) ll.textContent = lang === 'zh' ? '中文' : lang.toUpperCase(); const cf = document.getElementById('qb-lang-cur-flag'); if (cf) { const activeSvg = document.querySelector('#qb-lang-dock [data-set-lang="' + lang + '"] svg'); if (activeSvg) cf.innerHTML = activeSvg.outerHTML; }
    document.querySelectorAll<HTMLElement>('[data-i18n]').forEach((el) => {
      const k = el.dataset.i18n as keyof typeof D;
      const val = D[k];
      if (typeof val === 'string') {
        if (el.id === 'qb-pt' && selectedPt) return;
        el.textContent = val;
      }
    });
    document.querySelectorAll<HTMLInputElement>('[data-i18n-ph]').forEach((el) => {
      const k = el.dataset.i18nPh as keyof typeof D;
      const val = D[k];
      if (typeof val === 'string') el.placeholder = val;
    });
    const badge = document.getElementById('qb-mode-badge')!;
    badge.textContent = trainMode === 'exam' ? D.exam : D.study;
    const patInput = (document.getElementById('qb-patient') as HTMLInputElement).value.trim();
    document.getElementById('qb-pat-badge')!.textContent = patInput ? `${D.patPrefix}${patInput}` : D.patGeneral;
  };

  const setConn = (ok: boolean) => {
    const el = document.getElementById('qb-conn')!;
    el.textContent = ok ? '● LIVE' : '● OFF';
    el.style.color = ok ? '#3fb950' : '#f85149';
  };
  const log = (msg: string, col = '#c9d1d9') => {
    if (msg === undefined || msg === null) return; const _s = String(msg).trim(); if (!_s || _s === "undefined" || _s === "null") return;
    const el = document.getElementById('qb-log')!;
    el.innerHTML = `<div style="color:${col};margin-bottom:4px;">${msg}</div>` + el.innerHTML;
  };

  const applyVisualVisibility = () => {
    const isExam = trainMode === 'exam';
    const badge = document.getElementById('qb-mode-badge')!;
    const Dm = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru; badge.textContent = isExam ? Dm.exam : Dm.study;
    badge.style.color = isExam ? '#f85149' : '#d29922';
    const orgGrp = viewer?.body?.layers?.get?.('organ')?.group;
    if (orgGrp) orgGrp.visible = !isExam;
    flowGroup.visible = !isExam;
    viewer.body?.setSkinOpacity?.(isExam ? Math.max(0.45, skinOpacity) : skinOpacity);
    viewer.requestRender?.();
  };

  const updateWx = () => {
    const el = document.getElementById('qb-wx');
    if (!el) return;
    const names = { ru: ['Дерево 木','Огонь 火','Земля 土','Металл 金','Вода 水'], en: ['Wood 木','Fire 火','Earth 土','Metal 金','Water 水'], zh: ['木','火','土','金','水'] }[lang];
    const base: Record<Mer, number[]> = { LU:[0,0,0,1,0],LI:[0,0,0,1,0],ST:[0,0,1,0,0],SP:[0,0,1,0,0],HT:[0,1,0,0,0],SI:[0,1,0,0,0],BL:[0,0,0,0,1],KI:[0,0,0,0,1],PC:[0,1,0,0,0],TE:[0,1,0,0,0],GB:[1,0,0,0,0],LR:[1,0,0,0,0] };
    const w = [0, 0, 0, 0, 0];
    MERS.forEach(m => {
      const [qi, bl, ht, dm] = state[m];
      const mag = Math.abs(qi) + Math.abs(bl) + Math.max(0, ht) + Math.abs(dm);
      for (let i = 0; i < 5; i++) w[i] += mag * base[m][i];
      w[1] += Math.max(0, ht) * 1.4;
      w[2] += Math.max(0, dm) * 1.3;
      w[4] += Math.max(0, -qi);
    });
    const s = w.reduce((a, b) => a + b, 0) || 1;
    el.textContent = names.map((n, i) => `${n}:${Math.round(w[i]*100/s)}%`).join(' · ');
    const svg = document.getElementById('qb-star');
    if (svg) {
      const pts = [[60,16],[104,48],[88,98],[32,98],[16,48]];
      const cols = ["#2ea043","#f85149","#d29922","#c9d1d9","#58a6ff"];
      const poly = pts.map(p => p.join(',')).join(' ');
      const star = [0,2,4,1,3,0].map(i => pts[i].join(',')).join(' ');
      const circles = pts.map(([x,y], i) => `<circle cx="${x}" cy="${y}" r="${4 + Math.round((w[i]/s)*14)}" fill="${cols[i]}" fill-opacity="0.85"/><text x="${x}" y="${y+3}" font-size="8" fill="#fff" text-anchor="middle">${names[i].slice(-1)}</text>`).join('');
      svg.innerHTML = `<polygon points="${poly}" fill="none" stroke="#30363d"/><polyline points="${star}" fill="none" stroke="#484f58" stroke-dasharray="2,2"/>${circles}`;
    }
  };

  const fetchPreview = async () => {
    if (!selectedPt) return;
    const dep = parseFloat((document.getElementById('qb-depth') as HTMLInputElement).value);
    const pol = (document.getElementById('qb-pol') as HTMLSelectElement).value;
    const bdist = selectedPt.bone_distance_mm ?? 15;
    const isDistal = selectedPt.index === 1 || selectedPt.index === 11 || selectedPt.index === 45;
    const safeCeil = Number((isDistal ? Math.min(5.5, bdist * 0.7) : bdist * 0.85).toFixed(1));
    const qs = new URLSearchParams({ code: selectedPt.code, pol, dep: String(dep), lim: String(safeCeil), bone: selectedPt.nearest_bone || 'bone', lang });
    try {
      const r = await fetch(`/api/preview?${qs.toString()}`);
      if (r.ok) {
        const d = await r.json();
        const pv = document.getElementById('qb-preview')!;
        pv.textContent = d.preview || '';
        pv.style.borderColor = d.warn ? '#f85149' : '#1f6feb';
      }
    } catch {}
  };

  let caseAbort: AbortController | null = null;
  const loadCase = async () => {
    caseAbort?.abort();
    caseAbort = new AbortController();
    const sig = caseAbort.signal;
    const q = (document.getElementById('qb-query') as HTMLInputElement).value.trim();
    const pid = (document.getElementById('qb-patient') as HTMLInputElement).value.trim();
    const Dp = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru; document.getElementById('qb-pat-badge')!.textContent = pid ? `${Dp.patPrefix}${pid}` : Dp.patGeneral;
    const qs = new URLSearchParams({ lang });
    if (q) qs.set('q', q);
    if (pid) qs.set('patient', pid);
    try {
      const r = await fetch(`/api/case?${qs.toString()}`);
      if (!r.ok) throw new Error('http');
      const c = await r.json();
      setConn(true);
      vital = c.vital ?? 480;
      if (c.thresholds) { thSyn = c.thresholds.syndrome ?? thSyn; thDef = c.thresholds.deficiency ?? thDef; }
      document.getElementById('qb-vital')!.textContent = `Vital: ${vital}`;
      setClinicalText(c.summary || c.full || '');
      if (c.phase) (document.getElementById('qb-mode') as HTMLSelectElement).value = c.phase;
      MERS.forEach(m => state[m] = [0, 0, 0, 0]);
      if (c.target) for (const [m, v] of Object.entries(c.target)) if (state[m as Mer]) state[m as Mer] = [...(v as [number,number,number,number])];
      srvReport = c.report || c.full || '';
      document.getElementById('qb-card-body')!.textContent = srvReport;
      syncOrganGlow();
      applyVisualVisibility();
      updateWx();
      log((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).caseLoadedLog(c.id, String(c.phase || 'probe')), '#58a6ff');
    } catch {
      setConn(false);
      log(((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru) as any).noCoreCase || (lang === 'zh' ? '离线模式：本地病例库已加载' : lang === 'en' ? 'Offline mode: local case loaded' : 'Локальный режим: случай загружен'), '#8b949e');
    }
  };
  const flowGroup = new THREE.Group();
  flowGroup.renderOrder = 3;
  (viewer.lines?.group || viewer.scene)?.add(flowGroup);

  type FlowSpecies = 'qi' | 'blood' | 'heat' | 'damp';
  const channelTubes: { mer: Mer; mat: THREE.MeshBasicMaterial }[] = [];
  const flowPts: { mesh: THREE.Mesh; curve: THREE.Vector3[]; t: number; speed: number; mer: Mer; kind: FlowSpecies }[] = [];
  const coneGeo = new THREE.ConeGeometry(8.0, 22.0, 6);
  coneGeo.rotateX(Math.PI / 2);

  fetch('./data/meridians.json').then(r => r.json()).then(md => {
    const mersObj = md?.meridians || {};
    for (const [code, info] of Object.entries<any>(mersObj)) {
      const mer = code.replace(/[^A-Z]/g, '').slice(0, 2) as Mer;
      if (!MERS.includes(mer)) continue;
      const sides = info?.lines || {};
      for (const segList of Object.values<any>(sides)) {
        if (!Array.isArray(segList)) continue;
        for (const seg of segList) {
          const rawPts = seg?.pts || seg?.points || [];
          if (!Array.isArray(rawPts) || rawPts.length < 4) continue;
          const curvePts = rawPts.map((p: number[]) => new THREE.Vector3(p[0], p[1], p[2]));
          const catmull = new THREE.CatmullRomCurve3(curvePts);
          const tubeGeo = new THREE.TubeGeometry(catmull, Math.min(72, curvePts.length * 2), 3.0, 5, false);
          const tubeMat = new THREE.MeshBasicMaterial({ color: 0x334155, transparent: true, opacity: 0.0, depthTest: false });
          flowGroup.add(new THREE.Mesh(tubeGeo, tubeMat));
          channelTubes.push({ mer, mat: tubeMat });
          if (seg?.id && seg.id !== 'main') continue;
          const species: FlowSpecies[] = ['qi', 'blood', 'heat', 'damp'];
          species.forEach((kind, sIdx) => {
            for (let k = 0; k < 8; k++) {
              const mat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.0, depthTest: false, toneMapped: false });
              const mesh = new THREE.Mesh(coneGeo, mat);
              mesh.renderOrder = 25;
              flowGroup.add(mesh);
              flowPts.push({ mesh, curve: curvePts, t: (k / 8 + sIdx * 0.04) % 1, speed: 0.007, mer, kind });
            }
          });
        }
      }
    }
  }).catch(() => {});

  let ph = 0;
  const animTick = () => {
    ph += 0.09;
    if (viewer.lines?.group) {
      viewer.lines.group.visible = true;
      if (flowGroup.parent !== viewer.lines.group) viewer.lines.group.add(flowGroup);
    }
    if (trainMode === 'study') syncOrganGlow();
    let dirty = false;

    for (const ct of channelTubes) {
      const [qi, bl, ht, dm] = state[ct.mer];
      const mag = Math.abs(qi) + Math.abs(bl) + Math.max(0, ht) + Math.abs(dm);
      const showSick = mag > 0.28;
      const showCasc = channelFilter !== 'sick' && mag > 0.12;
      const showAll = channelFilter === 'all';
      if (showSick) {
        ct.mat.visible = true;
        if (ht > 0.25) ct.mat.color.setHex(0xff3b30);
        else if (bl > 0.25) ct.mat.color.setHex(0xbe123c);
        else if (dm > 0.25) ct.mat.color.setHex(0x0284c7);
        else ct.mat.color.setHex(0xfacc15);
        ct.mat.opacity = 0.68 + 0.22 * Math.sin(ph);
      } else if (showCasc || showAll) {
        ct.mat.visible = true;
        ct.mat.color.setHex(0x64748b);
        ct.mat.opacity = showCasc ? 0.24 : 0.12;
      } else {
        ct.mat.visible = false;
        ct.mat.opacity = 0;
      }
      dirty = true;
    }

    for (const fp of flowPts) {
      const [qi, bl, ht, dm] = state[fp.mer];
      const mat = fp.mesh.material as THREE.MeshBasicMaterial;
      let active = false;
      let step = fp.speed;
      if (fp.kind === 'qi') {
        active = Math.abs(qi) > 0.15 || Math.abs(bl) + Math.abs(ht) + Math.abs(dm) > 0.25;
        mat.color.setHex(qi < -0.2 ? 0xfacc15 : 0x38bdf8);
        step = qi < -0.2 ? fp.speed * 0.45 : fp.speed * 1.1;
        fp.mesh.scale.setScalar(qi < -0.2 ? 0.72 : 1.05);
      } else if (fp.kind === 'blood') {
        active = Math.abs(bl) > 0.2;
        mat.color.setHex(bl > 0.2 ? 0xdc2626 : 0xf472b6);
        step = bl > 0.2 ? fp.speed * 0.12 : fp.speed * 0.85;
        fp.mesh.scale.setScalar(bl > 0.2 ? (1.15 + 0.35 * Math.sin(ph * 1.5)) : 0.75);
      } else if (fp.kind === 'heat') {
        active = ht > 0.25;
        mat.color.setHex(0xff4500);
        step = fp.speed * 1.65;
        fp.mesh.scale.setScalar(1.15);
      } else if (fp.kind === 'damp') {
        active = dm > 0.25;
        mat.color.setHex(0x0ea5e9);
        step = fp.speed * 0.4;
        fp.mesh.scale.setScalar(1.25);
      }
      if (!active || trainMode === 'exam') { fp.mesh.visible = false; mat.opacity = 0; continue; }
      fp.mesh.visible = true;
      mat.opacity = 0.95;
      fp.t = (fp.t + step) % 1;
      const idx = Math.min(fp.curve.length - 2, Math.floor(fp.t * (fp.curve.length - 1)));
      const p0 = fp.curve[idx];
      const p1 = fp.curve[idx + 1] || p0;
      fp.mesh.position.copy(p0);
      fp.mesh.lookAt(p1);
      dirty = true;
    }
    if (dirty) viewer.requestRender?.();
    requestAnimationFrame(animTick);
  };
  requestAnimationFrame(animTick);
  const modalCard = document.getElementById('qb-modal-card')!;
  const modalSet = document.getElementById('qb-modal-settings')!;
  const modalReader = document.getElementById('qb-modal-reader')!;
  const modalAnam = document.getElementById('qb-modal-anamnesis')!;
  const closeModals = () => { modalCard.classList.remove('open'); modalSet.classList.remove('open'); modalReader.classList.remove('open'); modalAnam.classList.remove('open'); };

  const chipsBox = document.getElementById('qb-anam-chips')!;
  (window as any).__renderAnamChips = () => {
    const lblClear = lang === 'zh' ? '🧹 清除针刺探查数据' : (lang === 'en' ? '🧹 Clear probing tensor data' : '🧹 Стереть данные зондирования');
    const hintTxt = lang === 'zh' ? '未清除时，下次探查将基于已保存张量继续精化' : (lang === 'en' ? 'If kept, next probe refines from saved tensor' : 'Пока не стёрто — новый зонд уточняет сохранённый тензор');
    chipsBox.innerHTML = `<button type="button" id="qb-anam-clear-probe" class="qb-btn" style="padding:3px 9px;font-size:11px;border-color:#d29922;color:#e3b341;">${lblClear}</button><span style="font-size:10px;color:#8b949e;align-self:center;margin-left:4px;">${hintTxt}</span>`;
    document.getElementById('qb-anam-clear-probe')!.onclick = async () => {
      const pName = (document.getElementById('qb-anam-name') as HTMLInputElement)?.value?.trim() || '';
      try {
        const r = await fetch('/api/patient/clear_probe', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: pName }),
        });
        const j = await r.json();
        if (j?.ok) {
          log(`🧹 Данные зондирования для пациента «${j.patient}» очищены`, '#e3b341');
          if (typeof (window as any).__refreshAnamList === 'function') (window as any).__refreshAnamList(j.patients);
        }
      } catch (e) {
        log('⚠ Не удалось очистить данные зондирования (проверьте qibo)', '#f85149');
      }
    };
  };
  (window as any).__renderAnamChips?.(); document.querySelectorAll<HTMLButtonElement>('#qb-lang-dock [data-set-lang]').forEach((b) => b.classList.toggle('active', b.dataset.setLang === lang)); const ll = document.getElementById('qb-lang-lbl'); if (ll) ll.textContent = lang === 'zh' ? '中文' : lang.toUpperCase(); const cf = document.getElementById('qb-lang-cur-flag'); if (cf) { const activeSvg = document.querySelector('#qb-lang-dock [data-set-lang="' + lang + '"] svg'); if (activeSvg) cf.innerHTML = activeSvg.outerHTML; }
  const openReader = () => {
    document.getElementById('qb-reader-body')!.innerHTML = renderClinicalHTML(lastClinicalRaw);
    modalReader.classList.add('open');
  };
  document.getElementById('qb-expand-txt')!.onclick = openReader;
  document.getElementById('qb-close-reader')!.onclick = closeModals;
  modalReader.onclick = (e) => { if (e.target === modalReader) closeModals(); };
  window.addEventListener('keydown', (e) => {
    const tag = (e.target as HTMLElement)?.tagName;
    if ((e.key === 'f' || e.key === 'F' || e.key === 'а' || e.key === 'А') && tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'SELECT') {
      e.preventDefault();
      if (modalReader.classList.contains('open')) closeModals(); else openReader();
    }
  });

  document.getElementById('qb-open-card')!.onclick = () => {
    document.getElementById('qb-card-body')!.textContent = srvReport || document.getElementById('qb-text')!.textContent || '';
    updateWx();
    modalCard.classList.add('open');
  };
  document.getElementById('qb-close-card')!.onclick = closeModals;
  modalCard.onclick = (e) => { if (e.target === modalCard) closeModals(); };

  document.getElementById('qb-open-set')!.onclick = () => { modalSet.classList.add('open'); };

  const fillAnamForm = (pt?: any) => {
    (document.getElementById('qb-anam-name') as HTMLInputElement).value = pt?.patient_id || '';
    (document.getElementById('qb-anam-comp') as HTMLTextAreaElement).value = pt?.complaint || (document.getElementById('qb-query') as HTMLInputElement).value.trim() || '';
    (document.getElementById('qb-anam-tongue') as HTMLInputElement).value = pt?.tongue || '';
    (document.getElementById('qb-anam-pulse') as HTMLInputElement).value = pt?.pulse || '';
    (document.getElementById('qb-anam-thermo') as HTMLInputElement).value = pt?.thermo || '';
    (document.getElementById('qb-anam-sleep') as HTMLInputElement).value = pt?.sleep_diet || '';
    (document.getElementById('qb-anam-side') as HTMLSelectElement).value = pt?.side || 'neutral';
    (document.getElementById('qb-anam-bmi') as HTMLInputElement).checked = !!pt?.high_bmi;
  };

  const renderPatientList = (patients: any[], activeId?: string) => {
    const listEl = document.getElementById('qb-pat-list')!;
    if (!patients || !patients.length) {
      listEl.innerHTML = '<div style="color:#8b949e;padding:6px;">Сохранённых карт пока нет.</div>';
      return;
    }
    listEl.innerHTML = '';
    patients.forEach((pt) => {
      const row = document.createElement('div');
      const isAct = activeId && pt.patient_id === activeId;
      row.style.cssText = `display:flex;align-items:center;justify-content:space-between;gap:4px;padding:6px 7px;border-radius:5px;border:1px solid ${isAct ? '#58a6ff' : '#21262d'};background:${isAct ? 'rgba(88,166,255,0.12)' : '#0d1117'};cursor:pointer;`;
      const info = document.createElement('div');
      info.style.cssText = 'flex:1;min-width:0;';
      info.innerHTML = `<div style="font-weight:bold;color:#e6edf3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${pt.patient_id} <span style="color:#3fb950;font-weight:normal;">(V:${pt.vital_qi})</span></div><div style="color:#8b949e;font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${pt.complaint || (QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).noComplaints}</div>`;
      info.onclick = () => {
        fillAnamForm(pt);
        (document.getElementById('qb-patient') as HTMLInputElement).value = pt.patient_id || '';
        const Dp = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru;
        document.getElementById('qb-pat-badge')!.textContent = pt.patient_id ? `${Dp.patPrefix}${pt.patient_id}` : Dp.patGeneral;
        loadCase();
      };
      const del = document.createElement('button');
      del.type = 'button'; del.className = 'qb-btn danger'; del.style.cssText = 'padding:2px 6px;font-size:10px;flex-shrink:0;';
      del.textContent = '🗑'; del.title = (QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).delCardTitle;
      del.onclick = async (ev) => {
        ev.stopPropagation();
        const r = await fetch('/api/patient/delete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ patient_id: pt.patient_id, file: pt.file }) });
        const d = await r.json();
        renderPatientList(d.patients || [], d.active);
        log((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).logCardDeleted(pt.patient_id), '#d29922');
      };
      row.append(info, del);
      listEl.appendChild(row);
    });
  };

  const openAnamnesisModal = async () => {
    closeModals();
    modalAnam.classList.add('open');
    const typed = (document.getElementById('qb-query') as HTMLInputElement).value.trim();
    const curPat = (document.getElementById('qb-patient') as HTMLInputElement).value.trim();
    if (typed) (document.getElementById('qb-anam-comp') as HTMLTextAreaElement).value = typed;
    if (curPat) (document.getElementById('qb-anam-name') as HTMLInputElement).value = curPat;
    try {
      const r = await fetch('/api/patients');
      const d = await r.json();
      renderPatientList(d.patients || [], d.active);
    } catch {
      document.getElementById('qb-pat-list')!.textContent = (QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).logCardLoadErr;
    }
  };

  document.getElementById('qb-close-anam')!.onclick = closeModals;
  modalAnam.onclick = (e) => { if (e.target === modalAnam) closeModals(); };
  document.getElementById('qb-anam-new')!.onclick = () => {
    const pp = document.getElementById('qb-probe-panel');
    if (pp) pp.style.display = 'none';
    fillAnamForm();
  };

  let probePulseTimer: any = null;
  let probeBeaconMesh: THREE.Mesh | null = null;

  const clearProbeBeacon = () => {
    if (probePulseTimer) { clearInterval(probePulseTimer); probePulseTimer = null; }
    if (probeBeaconMesh) {
      probeBeaconMesh.parent?.remove(probeBeaconMesh);
      probeBeaconMesh.geometry?.dispose?.();
      (probeBeaconMesh.material as any)?.dispose?.();
      probeBeaconMesh = null;
    }
  };

  const setDockProbeMode = (active: boolean) => {
    const dock = document.getElementById('qb-dock')!;
    for (const ch of Array.from(dock.children) as HTMLElement[]) {
      if (ch.id === 'qb-dock-probe') {
        ch.style.display = active ? 'flex' : 'none';
      } else {
        ch.style.display = active ? 'none' : '';
      }
    }
    if (!active) clearProbeBeacon();
  };

  document.getElementById('qb-probe-exit')!.onclick = () => {
    setDockProbeMode(false);
    document.getElementById('qb-ask')?.click();
  };

  const lightUpPointBeacon = (ptObj: any) => {
    clearProbeBeacon();
    if (!ptObj) return;
    const rawPos = ptObj.position || ptObj.pos || ptObj.xyz || (Array.isArray(ptObj) ? ptObj : null);
    let vx = 0, vy = 0, vz = 0, hasPos = false;
    if (Array.isArray(rawPos) && rawPos.length >= 3) {
      [vx, vy, vz] = rawPos; hasPos = true;
    } else if (rawPos && typeof rawPos === 'object' && 'x' in rawPos) {
      vx = Number(rawPos.x); vy = Number(rawPos.y); vz = Number(rawPos.z); hasPos = true;
    } else if (typeof ptObj.x === 'number') {
      vx = ptObj.x; vy = ptObj.y; vz = ptObj.z; hasPos = true;
    }

    if (hasPos && viewer?.scene) {
      const geo = new THREE.SphereGeometry(9.0, 20, 20);
      const mat = new THREE.MeshBasicMaterial({ color: 0xffd700, transparent: true, opacity: 0.95, depthTest: false });
      probeBeaconMesh = new THREE.Mesh(geo, mat);
      probeBeaconMesh.position.set(vx, vy, vz);
      probeBeaconMesh.renderOrder = 999;
      (viewer.lines?.group || viewer.scene).add(probeBeaconMesh);
    }

    let tick = 0;
    probePulseTimer = setInterval(() => {
      tick++;
      const s = 0.75 + 0.65 * Math.abs(Math.sin(tick * 0.35));
      if (probeBeaconMesh) {
        probeBeaconMesh.scale.set(s, s, s);
        (probeBeaconMesh.material as THREE.MeshBasicMaterial).opacity = 0.45 + 0.55 * Math.abs(Math.sin(tick * 0.35));
      }
      viewer.requestRender?.();
    }, 80);
  };

  const focusAndBlinkPoint = (ptCode: string) => {
    if (!ptCode) return;
    const inp = document.getElementById('qb-pt-search') as HTMLInputElement | null;
    if (inp) inp.value = ptCode;
    findAndSelectPoint();
  };

  const applyProbeFrame = (d: any) => {
    setDockProbeMode(true);
    if (d?.target) {
      for (const m of MERS) {
        if (Array.isArray(d.target[m])) state[m] = [...d.target[m]] as [number, number, number, number];
      }
      syncOrganGlow();
      applyVisualVisibility();
      viewer.requestRender?.();
    }
    const ptCard = document.getElementById('qb-probe-pt-card')!;
    const qBox = document.getElementById('qb-probe-question')!;
    const gBox = document.getElementById('qb-probe-grades')!;
    const pLog = document.getElementById('qb-probe-log')!;

    if (d?.summary) {
      const line = document.createElement('div');
      line.style.marginBottom = '4px';
      line.textContent = d.summary;
      pLog.prepend(line);
    }

    if (d?.done) {
      clearProbeBeacon();
      ptCard.innerHTML = `<b style="color:#3fb950;">✅ Зондирование завершено</b><div style="font-size:11px;color:#c9d1d9;margin-top:4px;">${d.summary || ''}</div>`;
      qBox.textContent = 'Модель пациента сформирована из пустого состояния. Нажмите кнопку ниже, чтобы подобрать лечение по выявленному профилю.';
      gBox.innerHTML = `<button type="button" id="qb-probe-to-treat" class="qb-btn primary" style="grid-column:1/-1;padding:8px;">⚡ Перейти к лечению пациента</button>`;
      document.getElementById('qb-probe-to-treat')!.onclick = () => {
        setDockProbeMode(false);
        const modeSel = document.getElementById('qb-mode') as HTMLSelectElement | null;
        if (modeSel) modeSel.value = 'treat';
        if (d?.treat_case) {
          applyCase(d.treat_case);
          const recPt = d.treat_case.recommended_point;
          if (recPt) {
            try { focusAndBlinkPoint(recPt); } catch (_) {}
          }
        } else {
          document.getElementById('qb-ask')?.click();
        }
      };
      return;
    }

    const ptCode = d?.point?.code || '';
    const ptName = d?.point?.name || '';
    const howTxt = d?.how_to_needle || d?.canon || '';
    const whatTxt = d?.expected_features || '';
    try { focusAndBlinkPoint(ptCode); } catch (e) { console.warn('focusAndBlinkPoint:', e); }

    ptCard.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <b style="color:#ffd700;font-size:13px;">🎯 Шаг ${d.step}/${d.max_steps}: ${ptCode} (${ptName})</b>
        <span style="font-size:10px;color:#8b949e;">H=${d.entropy_bits ?? '—'} бит · EIG=${d.eig_bits ?? '—'}</span>
      </div>
      <div style="font-size:11.5px;color:#e6edf3;margin-top:6px;line-height:1.45;"><b>Куда и как колоть:</b> ${howTxt}</div>
    `;

    qBox.innerHTML = `<b style="color:#58a6ff;">Какие ощущения/феномены ловить:</b><div style="margin-top:4px;">${whatTxt}</div>`;

    const grades = [
      { val: 0.0, lbl: '0 · Нет отклика' },
      { val: 0.33, lbl: '1 · Слабо' },
      { val: 0.66, lbl: '2 · Умеренно' },
      { val: 1.0, lbl: '3 · Сильно / ярко' },
    ];
    gBox.innerHTML = '';
    for (const g of grades) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = g.val > 0 ? 'qb-btn primary' : 'qb-btn';
      btn.style.cssText = 'padding:7px 6px;font-size:11px;';
      btn.textContent = g.lbl;
      btn.onclick = async () => {
        const resp = await fetch('/api/probe/step', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ patient: d.patient, lang, intensity: g.val, grade_label: g.lbl })
        });
        const nxt = await resp.json();
        applyProbeFrame(nxt);
      };
      gBox.appendChild(btn);
    }
  };

  const startActiveProbe = async () => {
    const btnD = document.getElementById('qb-direct-probe') as HTMLButtonElement | null;
    if (btnD?.disabled) return;
    if (btnD) { btnD.disabled = true; btnD.textContent = '⏳ Зонд...'; }
    const name = (document.getElementById('qb-anam-name') as HTMLInputElement).value.trim() || (document.getElementById('qb-patient') as HTMLInputElement).value.trim();
    closeModals();
    setDockProbeMode(true);
    document.getElementById('qb-probe-pt-card')!.innerHTML = '<b style="color:#58a6ff;">⏳ Расчёт оптимальной точки по графу (EIG)...</b>';
    document.getElementById('qb-probe-question')!.textContent = 'Синхронизация с ядром...';
    document.getElementById('qb-probe-grades')!.innerHTML = '';
    try {
      const r = await fetch('/api/probe/start', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ patient: name, lang })
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const d = await r.json();
      setConn(true);
      if (d?.patient) {
        (document.getElementById('qb-anam-name') as HTMLInputElement).value = d.patient;
        (document.getElementById('qb-patient') as HTMLInputElement).value = d.patient;
        document.getElementById('qb-pat-badge')!.textContent = `пациент: ${d.patient}`;
      }
      applyProbeFrame(d);
    } catch (err: any) {
      setConn(false);
      const msg = String(err?.message || err || 'NetworkError');
      document.getElementById('qb-probe-pt-card')!.innerHTML = `<b style="color:#f85149;">⚠ Ошибка запуска зонда</b><div style="font-size:11px;color:#c9d1d9;margin-top:4px;">${msg}</div>`;
      log(`⚠ Ошибка зонда: ${msg}`, '#f85149');
    } finally {
      if (btnD) { btnD.disabled = false; btnD.textContent = '🧭 Зонд'; }
    }
  };

  document.getElementById('qb-anam-probe')!.onclick = startActiveProbe;
  document.getElementById('qb-direct-probe')!.onclick = startActiveProbe;
  document.getElementById('qb-open-anam')!.addEventListener('click', openAnamnesisModal);
  document.getElementById('qb-pat-badge')!.style.cursor = 'pointer';
  document.getElementById('qb-pat-badge')!.addEventListener('click', openAnamnesisModal);

  document.getElementById('qb-anam-submit')!.onclick = async () => {
    const name = (document.getElementById('qb-anam-name') as HTMLInputElement).value.trim();
    const complaint = (document.getElementById('qb-anam-comp') as HTMLTextAreaElement).value.trim();
    const tongue = (document.getElementById('qb-anam-tongue') as HTMLInputElement).value.trim();
    const pulse = (document.getElementById('qb-anam-pulse') as HTMLInputElement).value.trim();
    const thermo = (document.getElementById('qb-anam-thermo') as HTMLInputElement).value.trim();
    const sleep_diet = (document.getElementById('qb-anam-sleep') as HTMLInputElement).value.trim();
    const side = (document.getElementById('qb-anam-side') as HTMLSelectElement).value;
    const high_bmi = (document.getElementById('qb-anam-bmi') as HTMLInputElement).checked;
    try {
      const r = await fetch('/api/patient/save', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lang, name, complaint, tongue, pulse, thermo, sleep_diet, side, high_bmi })
      });
      const d = await r.json();
      if (d?.case) {
        const c = d.case;
        (document.getElementById('qb-patient') as HTMLInputElement).value = name;
        (document.getElementById('qb-query') as HTMLInputElement).value = complaint;
        const D = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru;
        document.getElementById('qb-pat-badge')!.textContent = name ? `${D.patPrefix}${name}` : D.patGeneral;
        currentPhase = c.phase || 'probe';
        (document.getElementById('qb-mode') as HTMLSelectElement).value = currentPhase;
        setVital(c.vital ?? 480);
        setClinicalText(c.summary || '');
        document.getElementById('qb-card-body')!.textContent = c.report || c.summary || '';
        initialSick = new Set(c.initial_sick || []);
        healedSet = new Set();
        if (c.target) for (const [m, v] of Object.entries(c.target)) if (state[m as Mer]) state[m as Mer] = [...(v as [number,number,number,number])];
        if (c.state) for (const [m, v] of Object.entries(c.state)) if (curState[m as Mer]) curState[m as Mer] = [...(v as [number,number,number,number])];
        syncStateTo3D();
        closeModals();
        log((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).logCardSaved(name || 'general', c.id), '#3fb950');
      }
    } catch {
      log((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).logCardSaveErr, '#f85149');
    }
  };

  document.getElementById('qb-close-set')!.onclick = closeModals;
  modalSet.onclick = (e) => { if (e.target === modalSet) closeModals(); };
  window.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModals(); });

  document.getElementById('qb-copy-rep')!.onclick = () => {
    const txt = document.getElementById('qb-card-body')!.textContent || '';
    navigator.clipboard?.writeText?.(txt);
    log((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).logCopied, '#3fb950');
  };

  document.getElementById('qb-skin-range')!.addEventListener('input', (e) => {
    const v = parseInt((e.target as HTMLInputElement).value, 10);
    document.getElementById('qb-skin-val')!.textContent = `${v}%`;
    skinOpacity = v / 100;
    applyVisualVisibility();
  });

  
  const langDock = document.getElementById('qb-lang-dock');
  const langTrigger = document.getElementById('qb-lang-trigger');
  if (langTrigger && langDock) {
    langTrigger.onclick = (e) => {
      e.stopPropagation();
      langDock.classList.toggle('open');
    };
    document.addEventListener('click', (e) => {
      if (!langDock.contains(e.target as Node)) langDock.classList.remove('open');
    });
    langDock.querySelectorAll<HTMLButtonElement>('[data-set-lang]').forEach((btn) => {
      btn.onclick = (e) => {
        e.stopPropagation();
        const next = (btn.dataset.setLang || 'ru') as 'ru' | 'en' | 'zh';
        langDock.classList.remove('open');
        const sel = document.getElementById('qb-lang-sel') as HTMLSelectElement | null;
        if (sel) sel.value = next;
        const changed = next !== lang;
        lang = next;
        document.getElementById('qb-lang-lbl')!.textContent = lang === 'zh' ? '中文' : lang.toUpperCase();
        applyUiLocale();
        if (changed) loadCase();
      };
    });
  }

  document.getElementById('qb-apply-set')!.onclick = () => {
    trainMode = (document.getElementById('qb-train-mode') as HTMLSelectElement).value as 'study' | 'exam';
    channelFilter = (document.getElementById('qb-chan-filter') as HTMLSelectElement).value as 'sick' | 'cascade' | 'all';
    const newLang = (document.getElementById('qb-lang-sel') as HTMLSelectElement).value as 'ru' | 'en' | 'zh';
    const langChanged = newLang !== lang;
    lang = newLang;
    document.getElementById('qb-lang-lbl')!.textContent = lang.toUpperCase(); applyUiLocale();
    applyVisualVisibility();
    closeModals();
    if (langChanged || (document.getElementById('qb-patient') as HTMLInputElement).value.trim()) loadCase();
  };

  const selectPointObj = (pt: any) => {
    if (!pt?.code) return;
    selectedPt = pt;
    const bdist = pt.bone_distance_mm ?? 15;
    const isDistal = pt.index === 1 || pt.index === 11 || pt.index === 45;
    const safe = Number((isDistal ? Math.min(5.5, bdist * 0.7) : bdist * 0.85).toFixed(1));
    document.getElementById('qb-pt')!.textContent = `${pt.code} (${pt.name_zh}) · ${pt.meridian}`;
    const dictCur: any = QIBO_DICT[lang as UiLang] || QIBO_DICT.ru;
    const boneTxt = typeof dictCur.boneSafe === 'function'
      ? dictCur.boneSafe(pt.nearest_bone, bdist, safe)
      : (lang === 'zh'
          ? `最近骨：${pt.nearest_bone || '—'} (${bdist} mm · 安全 ≤ ${safe} mm)`
          : lang === 'en'
            ? `Bone: ${pt.nearest_bone || '—'} (${bdist} mm · safe ≤ ${safe} mm)`
            : `Кость: ${pt.nearest_bone || '—'} (${bdist} мм · безопасно ≤ ${safe} мм)`);
    document.getElementById('qb-bone')!.textContent = boneTxt;
    const sl = document.getElementById('qb-depth') as HTMLInputElement;
    sl.value = String(Math.min(35, safe));
    document.getElementById('qb-dval')!.textContent = `${sl.value} ${(QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).mmUnit}`;
    fetchPreview();
    if (typeof explorer?.select === 'function') {
      explorer.select(pt, true, true);
    }
    if (typeof viewer.focusPoint === 'function') {
      viewer.focusPoint(pt, 520, true);
    }
    try { lightUpPointBeacon(pt); } catch (_) {}
  };

  const normPy = (s: any) =>
    String(s || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '');

  const findAndSelectPoint = () => {
    const rawInput = (document.getElementById('qb-pt-search') as HTMLInputElement).value.trim();
    const rawNorm = normPy(rawInput);
    const rawZh = rawInput.replace(/[^\u4e00-\u9fff]/g, '');
    const matchBox = document.getElementById('qb-pt-matches');
    if (matchBox) { matchBox.innerHTML = ''; matchBox.style.display = 'none'; }
    if (!rawNorm && !rawZh) return;

    const pts = viewer.atlas?.points || explorer?.atlas?.points || [];
    const sidePref = ((document.getElementById('qb-anam-side') as HTMLSelectElement)?.value || '').toLowerCase();
    const wantSide = sidePref === 'right' ? 'R' : 'L';

    const exact = pts.filter((p: any) => {
      const c = normPy(p.code);
      const py = normPy(p.name_pinyin || p.pinyin);
      const zh = String(p.name_zh || '').trim();
      return (rawNorm && (c === rawNorm || py === rawNorm)) || (rawZh && zh === rawZh);
    });
    const fuzzy = exact.length ? exact : pts.filter((p: any) => {
      const c = normPy(p.code);
      const py = normPy(p.name_pinyin || p.pinyin);
      const zh = String(p.name_zh || '').trim();
      return (rawNorm && (c.startsWith(rawNorm) || py.startsWith(rawNorm) || (rawNorm.length >= 4 && py.includes(rawNorm))))
          || (rawZh && zh.includes(rawZh));
    });

    // Динамически собираем уникальные точки по коду из результатов поиска (zero-hardcode)
    const byCode = new Map<string, any>();
    for (const p of fuzzy) {
      const codeKey = String(p.code || '');
      if (!codeKey) continue;
      if (!byCode.has(codeKey) || String(p.side || '').toUpperCase() === wantSide) {
        byCode.set(codeKey, p);
      }
    }
    const candidates = Array.from(byCode.values()).slice(0, 8);
    const hit = candidates[0];

    if (hit) {
      selectPointObj(hit);
      if (candidates.length > 1 && matchBox) {
        matchBox.style.display = 'flex';
        candidates.forEach((cand) => {
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'qb-btn';
          btn.style.cssText = 'padding:2px 6px;font-size:10.5px;border-color:#388bfd;color:#79c0ff;';
          btn.textContent = `${cand.code} ${cand.name_zh || ''} (${cand.name_pinyin || ''})`;
          btn.onclick = () => {
            selectPointObj(cand);
            log(lang === 'zh' ? `已切换穴位：${cand.code} ${cand.name_pinyin || ''} (${cand.name_zh})` : lang === 'en' ? `Switched to: ${cand.code} ${cand.name_pinyin || ''} (${cand.name_zh})` : `Выбрана точка: ${cand.code} ${cand.name_pinyin || ''} (${cand.name_zh})`, '#58a6ff');
          };
          matchBox.appendChild(btn);
        });
      }
      log(lang === 'zh' ? `已定位穴位：${hit.code} ${hit.name_pinyin || ''} (${hit.name_zh})` : lang === 'en' ? `Point located: ${hit.code} ${hit.name_pinyin || ''} (${hit.name_zh})` : `Найдена точка: ${hit.code} ${hit.name_pinyin || ''} (${hit.name_zh})`, '#3fb950');
    } else {
      log(lang === 'zh' ? `未找到穴位：${rawInput}` : lang === 'en' ? `Point not found: ${rawInput}` : `Точка не найдена: ${rawInput}`, '#d29922');
    }
  };

  let downX = 0, downY = 0;
  document.getElementById('gl')?.addEventListener('pointerdown', (ev: PointerEvent) => { downX = ev.clientX; downY = ev.clientY; });
  document.getElementById('gl')?.addEventListener('pointerup', (ev: PointerEvent) => {
    if (Math.hypot(ev.clientX - downX, ev.clientY - downY) > 4) return;
    const pickId = viewer.pick?.(ev.clientX, ev.clientY);
    if (pickId != null && pickId >= 0) {
      const pts = viewer.atlas?.points || explorer?.atlas?.points || [];
      const pt = typeof pickId === 'number' ? pts[pickId] : pickId;
      if (pt?.code) selectPointObj(pt);
    }
  });

  document.getElementById('qb-depth')!.addEventListener('input', (e) => {
    document.getElementById('qb-dval')!.textContent = `${(e.target as HTMLInputElement).value} ${(QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).mmUnit}`;
    fetchPreview();
  });
  document.getElementById('qb-pol')!.addEventListener('change', fetchPreview);


  const saveTensorBtn = document.getElementById('qb-save-tensor');
  const saveTensorTip = document.getElementById('qb-save-tensor-tip');
  const saveTensorWrap = document.getElementById('qb-save-tensor-wrap');
  if (saveTensorBtn && saveTensorTip && saveTensorWrap) {
    saveTensorBtn.addEventListener('mouseenter', () => { saveTensorTip.style.display = 'block'; });
    saveTensorBtn.addEventListener('mouseleave', () => { saveTensorTip.style.display = 'none'; });
    saveTensorBtn.addEventListener('click', async () => {
      const pName = (document.getElementById('qb-patient') as HTMLInputElement)?.value?.trim() || '';
      const lastCode = saveTensorWrap.dataset.lastCode || '';
      try {
        const r = await fetch('/api/patient/commit_tensor', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ patient: pName, code: lastCode, state }),
        });
        const j = await r.json();
        if (j?.ok) {
          saveTensorTip.style.display = 'none';
          saveTensorWrap.style.display = 'none';
          log(
            j.saved_to_disk
              ? `💾 Сдвиг тензоров после укола${lastCode ? ' ' + lastCode : ''} сохранён в модель пациента «${j.patient}»`
              : `💾 Сдвиг тензоров обновлён в текущей сессии (укажите имя пациента, чтобы сохранить на диск)`,
            '#3fb950'
          );
          if (typeof (window as any).__refreshAnamList === 'function') (window as any).__refreshAnamList(j.patients);
        }
      } catch (_) {
        log('⚠ Не удалось сохранить тензор в модель (проверьте qibo)', '#f85149');
      }
    });
  }

  document.getElementById('qb-insert')!.addEventListener('click', async () => {
    if (!selectedPt) { log((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru).pickFirst, '#d29922'); return; }
    const depth = parseFloat((document.getElementById('qb-depth') as HTMLInputElement).value);
    const pol = (document.getElementById('qb-pol') as HTMLSelectElement).value;
    const mode = (document.getElementById('qb-mode') as HTMLSelectElement).value;
    const bdist = selectedPt.bone_distance_mm ?? 15;
    const isDistal = selectedPt.index === 1 || selectedPt.index === 11 || selectedPt.index === 45;
    const safeCeil = Number((isDistal ? Math.min(5.5, bdist * 0.7) : bdist * 0.85).toFixed(1));
    const pid = (document.getElementById('qb-patient') as HTMLInputElement).value.trim();
    try {
      const r = await fetch('/api/needle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: selectedPt.code, polarity: pol, mode, depth_mm: depth, bone_dist_mm: safeCeil, bone: selectedPt.nearest_bone || 'bone', lang, patient: pid })
      });
      if (!r.ok) throw new Error('http');
      const d = await r.json();
      setConn(true);
      vital = d.vital ?? vital;
      document.getElementById('qb-vital')!.textContent = `Vital: ${vital}`;
      if (d.phase) (document.getElementById('qb-mode') as HTMLSelectElement).value = d.phase;
      if (d.state) {
        for (const [m, v] of Object.entries(d.state)) if (state[m as Mer]) state[m as Mer] = [...(v as [number,number,number,number])];
        if (trainMode === 'study') syncOrganGlow();
        updateWx();
      }
      const saveWrap = document.getElementById('qb-save-tensor-wrap');
      if (saveWrap && d.ok && !d.warn && mode === 'treat') {
        saveWrap.style.display = 'block';
        saveWrap.dataset.lastCode = selectedPt.code;
      }
      log(d.verdict, d.critical ? '#f85149' : d.warn ? '#d29922' : d.praise ? '#ffd700' : '#3fb950');
      const box = document.getElementById('qb-text')!;
      box.style.borderLeftColor = d.praise ? '#ffd700' : d.critical ? '#f85149' : '#3fb950';
      if (d.full) setClinicalText(d.full);
      if (d.report) {
        srvReport = d.report;
        document.getElementById('qb-card-body')!.textContent = srvReport;
      }
    } catch {
      setConn(false);
      log(((QIBO_DICT[lang as UiLang] || QIBO_DICT.ru) as any).noCoreNeedle || (lang === 'zh' ? '本地仿真引擎就绪' : lang === 'en' ? 'Local simulation engine ready' : 'Локальный симулятор готов'), '#f85149');
    }
  });

  document.getElementById('qb-pt-find')!.onclick = findAndSelectPoint;
  document.getElementById('qb-pt-search')!.addEventListener('keydown', (e) => { if (e.key === 'Enter') findAndSelectPoint(); });
  document.getElementById('qb-next')!.onclick = loadCase;
  document.getElementById('qb-ask')!.onclick = loadCase;
  document.getElementById('qb-query')!.addEventListener('keydown', (e) => { if (e.key === 'Enter') loadCase(); });

  viewer.body?.want?.('organ', true);
  viewer.body?.load?.('organ')?.catch?.(() => {});
  document.getElementById('qb-vfront')?.addEventListener('click', () => { viewer.setView?.('front', true); });

  // Плавное управление камерой с клавиатуры (WASD / ЦФЫВ + Q/E)
  const keysDown = new Set<string>();
  const mapKey = (k: string) => {
    const c = k.toLowerCase();
    if (c === 'w' || c === 'ц' || c === 'arrowup') return 'w';
    if (c === 's' || c === 'ы' || c === 'arrowdown') return 's';
    if (c === 'a' || c === 'ф' || c === 'arrowleft') return 'a';
    if (c === 'd' || c === 'в' || c === 'arrowright') return 'd';
    if (c === 'q' || c === 'й') return 'q';
    if (c === 'e' || c === 'у') return 'e';
    return '';
  };
  window.addEventListener('keydown', (e) => {
    const tag = (e.target as HTMLElement)?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (document.querySelector('.qb-backdrop.open')) return;
    const mk = mapKey(e.key);
    if (mk) { e.preventDefault(); keysDown.add(mk); }
  });
  window.addEventListener('keyup', (e) => {
    const mk = mapKey(e.key);
    if (mk) keysDown.delete(mk);
  });
  window.addEventListener('blur', () => keysDown.clear());

  let lastCamTs = performance.now();
  const stepCameraKeys = (now: number) => {
    const dt = Math.min(0.05, Math.max(0.001, (now - lastCamTs) / 1000));
    lastCamTs = now;
    if (keysDown.size > 0 && viewer?.camera && viewer?.controls) {
      const cam = viewer.camera;
      const ctrl = viewer.controls;
      const offset = cam.position.clone().sub(ctrl.target);
      let changed = false;

      const dxKey = (keysDown.has('d') ? 1 : 0) - (keysDown.has('a') ? 1 : 0);
      const dyKey = (keysDown.has('w') ? 1 : 0) - (keysDown.has('s') ? 1 : 0);
      if (dxKey !== 0 || dyKey !== 0) {
        cam.updateMatrixWorld();
        const right = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0);
        const up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
        const panSpeed = Math.max(220, offset.length() * 0.55) * dt;
        const delta = right.multiplyScalar(dxKey * panSpeed).addScaledVector(up, dyKey * panSpeed);
        ctrl.target.add(delta);
        cam.position.add(delta);
        ctrl.update();
        viewer.requestRender?.();
      }
    }
    requestAnimationFrame(stepCameraKeys);
  };
  requestAnimationFrame(stepCameraKeys);

  document.getElementById('qb-vback')?.addEventListener('click', () => { viewer.setView?.('back', true); });
  document.getElementById('qb-vleft')?.addEventListener('click', () => { viewer.setView?.('left', true); });
  document.getElementById('qb-vright')?.addEventListener('click', () => { viewer.setView?.('right', true); });
  applyVisualVisibility();
  setTimeout(() => {
    applyVisualVisibility();
    viewer.lines?.group?.traverse?.((o: any) => {
      if (o.isLine && o.material) { o.material.transparent = true; o.material.opacity = 0.08; }
    });
    viewer.requestRender?.();
  }, 600);
  try { (viewer as any).lensShift = -175; viewer.applyLens?.(); viewer.requestRender?.(); } catch {}
  (window as any).thhfProbe = () => {
    const dockRect = document.getElementById('qb-dock')!.getBoundingClientRect();
    const pt2d = selectedPt && viewer.project ? viewer.project(new THREE.Vector3(...selectedPt.pos)) : null;
    return {
      selected: selectedPt?.code || null,
      pt2d: pt2d ? { x: Math.round(pt2d.x), y: Math.round(pt2d.y) } : null,
      dockLeft: Math.round(dockRect.left),
      occludedByDock: !!(pt2d && pt2d.x >= dockRect.left),
      trainMode,
      vital
    };
  };
  applyUiLocale();
  loadCase();
}
