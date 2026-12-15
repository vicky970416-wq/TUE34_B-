import { createGame, getGame, act } from './api.js';
import { Sound } from './audio.js';
import { renderStability, flyCard, explosion, fakeBomb, hearts } from './fx.js';

const $ = (s) => document.querySelector(s);
const SYMBOLS = ['●', '■', '▲', '◆', '★', '✚', '⬟', '☗'];
// Okabe-Ito 色盲友善配色 + 符號 + 名牌
export const PLAYER_COLORS = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00', '#CC79A7', '#BBBBBB'];

const S = {
  gid: null, st: null, viewer: null, busy: false, aiTimer: null,
  selNum: null, selSkill: null, bonusSel: null, appearances: [],
  unmaskedTurn: null, config: null, scene: null, setup: { count: 4, mode: 'solo' },
};

// ============================================================ 工具
let toastTimer = null;
function toast(msg, kind = 'error') {
  const el = $('#toast');
  el.textContent = msg;
  el.className = 'ui' + (kind === 'info' ? ' info' : '');
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 3500);
}
const pById = (id) => S.st.players.find((p) => p.id === id);
const sym = (id) => SYMBOLS[id % 8];
const color = (id) => PLAYER_COLORS[id % 8];
const skillZh = (k) => (S.st && S.st.skill_zh[k]) || k;

// ============================================================ 設定畫面
function buildSetup() {
  const cs = $('#count-seg');
  cs.innerHTML = '';
  for (let n = 3; n <= 8; n++) {
    const l = document.createElement('label');
    l.innerHTML = `<input type="radio" name="count" value="${n}"> ${n} 人`;
    l.querySelector('input').checked = n === S.setup.count;
    l.querySelector('input').addEventListener('change', () => { S.setup.count = n; buildRows(); });
    cs.appendChild(l);
  }
  document.querySelectorAll('input[name=mode]').forEach((r) =>
    r.addEventListener('change', () => { S.setup.mode = r.value; buildRows(true); }));
  const range = $('#bomb-range'), num = $('#bomb-input');
  range.addEventListener('input', () => { num.value = range.value; });
  num.addEventListener('input', () => { if (num.value !== '') range.value = num.value; });
  buildRows(true);
}

function buildRows(resetTypes = false) {
  const box = $('#player-rows');
  const old = [...box.querySelectorAll('.prow')].map((r) => ({
    name: r.querySelector('input').value, type: r.querySelector('select').value, look: r.querySelector('.look-select')?.value,
  }));
  box.innerHTML = '';
  for (let i = 0; i < S.setup.count; i++) {
    const prev = old[i];
    const defType = S.setup.mode === 'hotseat' ? 'human' : (i === 0 ? 'human' : 'ai');
    const row = document.createElement('div');
    row.className = 'prow';
    row.innerHTML = `<span class="sym" style="color:${color(i)}">${sym(i)}</span>
      <input type="text" maxlength="12" placeholder="玩家名稱">
      <select class="type-select" aria-label="玩家類型"><option value="human">真人</option><option value="ai">電腦</option></select>
      <select class="look-select" aria-label="角色造型">
        <option value="0">暖棕瀏海</option><option value="1">冷調短鮑伯</option><option value="2">雙丸子頭</option><option value="3">俐落短髮</option>
        <option value="4">金棕長髮</option><option value="5">自然捲髮</option><option value="6">紫色鮑伯</option><option value="7">深色俐落風</option>
      </select>`;
    row.querySelector('input').value = prev && prev.name ? prev.name : `玩家${i + 1}`;
    row.querySelector('.type-select').value = resetTypes || !prev ? defType : prev.type;
    row.querySelector('.look-select').value = prev && prev.look != null ? prev.look : String(i % 8);
    box.appendChild(row);
  }
}

function readSetup() {
  const players = [...document.querySelectorAll('#player-rows .prow')].map((r) => ({
    name: r.querySelector('input').value.trim(),
    is_ai: r.querySelector('select').value === 'ai',
  }));
  const bomb = Number($('#bomb-input').value);
  const appearances = [...document.querySelectorAll('#player-rows .prow')].map((r) => Number(r.querySelector('.look-select').value));
  return { players, bomb, appearances };
}

async function startGame(config) {
  $('#setup-error').textContent = '';
  try {
    const d = await createGame({ players: config.players, bomb: config.bomb });
    S.config = config;
    S.appearances = config.appearances || [];
    S.gid = d.state.game_id;
    S.st = d.state;
    S.lastTurn = null; S.overAt = 0; S.cardAt = 0; S.viewer = null; S.selNum = S.selSkill = S.bonusSel = null; S.unmaskedTurn = null;
    clearTimeout(S.aiTimer); S.aiTimer = null;
    await syncViewer();
    $('#setup').hidden = true;
    $('#game').hidden = false;
    $('#modal-over').hidden = true;
    $('#modal-assign').hidden = true;
    render();
    scheduleAI();
  } catch (e) {
    $('#setup-error').textContent = e.message || '建立遊戲失敗';
  }
}

// ============================================================ 檢視者(隱藏手牌)
function computeViewer(st) {
  const humans = st.players.filter((p) => !p.is_ai);
  if (humans.length === 1) return humans[0].id;
  if (humans.length === 0) return null;
  const cur = st.players.find((p) => p.id === st.current_player_id);
  if (cur && !cur.is_ai && S.unmaskedTurn === st.turn_count && st.phase !== 'game_over') return cur.id;
  return null;
}
async function syncViewer() {
  const v = computeViewer(S.st);
  if (v !== S.viewer) {
    S.viewer = v;
    const d = await getGame(S.gid, v);
    S.st = d.state;
  }
}

// ============================================================ 操作
async function doAction(body) {
  if (S.busy || !S.gid) return;
  S.busy = true;
  const gid = S.gid;
  try {
    const d = await act(gid, { ...body, viewer: S.viewer });
    if (gid !== S.gid) return;
    S.st = d.state;
    showEvents(d.events);
    await syncViewer();
    return true;
  } catch (e) {
    Sound.play('error');
    toast(e.message || '操作失敗');
  } finally {
    S.busy = false;
    if (gid === S.gid) { render(); scheduleAI(); }
  }
}

function showEvents(events) {
  const important = ['fake_bomb', 'fog', 'bomb_check', 'shield_used', 'bonus_triggered', 'bonus_blocked', 'explosion', 'assign', 'reverse'];
  const last = [...events].reverse().find((e) => important.includes(e.type)) || events[events.length - 1];
  if (last) $('#hint').textContent = last.message;
  Sound.playEvents(events, S.st);
  if (S.scene && S.scene.onEvents) S.scene.onEvents(events, S.st);
  playFx(events);
  popTotal();
}

function playFx(events) {
  for (const e of events) {
    const d = e.data || {};
    if (e.type === 'card_played' || e.type === 'skill_used') {
      const skill = e.type === 'skill_used';
      flyCard({
        skill,
        front: skill ? skillZh(d.skill) : String(d.card),
        effect: skill ? SKILL_SHORT[d.skill] : `+${d.value}`,
        from: pById(e.player_id).is_ai ? null : S.flyFrom,
      });
      S.flyFrom = null;
      S.cardAt = Date.now();
    } else if (e.type === 'explosion') {
      uiShake();
      explosion();
      if (d.lethal) S.overAt = Date.now() + 1500;   // 先看完爆炸再跳結算
    } else if (e.type === 'fake_bomb') {
      fakeBomb();
    }
  }
}

const SKILL_SHORT = {
  shield: '擋下爆炸', rewind: '總數 −5', redraw: '換一張牌', double: '下張 ×2',
  reverse: '方向反轉', assign: '連出兩張', fog: '總數隱藏',
};

function markFlyFrom(sel) {
  const el = document.querySelector(sel);
  if (!el) return;
  const r = el.getBoundingClientRect();
  S.flyFrom = { x: r.x + r.width / 2, y: r.y + r.height / 2 };
}

function popTotal() {
  const el = $('#total');
  el.classList.remove('pop'); void el.offsetWidth; el.classList.add('pop');
}
function uiShake() {
  const g = $('#game');
  g.classList.remove('shake'); void g.offsetWidth; g.classList.add('shake');
}

function scheduleAI() {
  if (S.aiTimer || !S.st || S.st.phase === 'game_over') return;
  const cur = pById(S.st.current_player_id);
  if (!cur || !cur.is_ai) return;
  const gid = S.gid;
  S.aiTimer = setTimeout(async () => {
    S.aiTimer = null;
    if (gid !== S.gid) return;
    await doAction({ type: 'ai_step' });
  }, Math.max(750, 2100 - (Date.now() - (S.cardAt || 0))));   // 等飛牌播完
}

function actingPlayerId() {
  // 操作者:目前的檢視者(真人)。若沒有,代表尚未換人確認,不應有操作。
  return S.viewer;
}

// ============================================================ 繪製
function render() {
  const st = S.st;
  if (!st) return;
  if (!st.fogged) $('#total').textContent = st.total;
  $('#bomb').textContent = st.bomb;
  $('#direction').textContent = st.direction === 1 ? '⟳ 順時針' : '⟲ 逆時針';
  const ratio = st.fogged ? 0 : Math.min(st.ratio, 1);
  const fill = $('#meter-fill');
  fill.style.width = `${ratio * 100}%`;
  fill.style.background = ratio >= 0.8 ? 'var(--red)' : ratio >= 0.6 ? 'var(--amber)' : 'var(--green)';

  if (S.lastTurn !== st.turn_count && st.phase !== 'game_over' && S.lastTurn != null) Sound.play('turn');
  S.lastTurn = st.turn_count;
  renderPlayers(st);
  renderLog(st);
  renderHand(st);
  renderModals(st);
  renderStability(st, { color, symbol: sym });
  if (S.scene) S.scene.update(st);
}

function renderPlayers(st) {
  const ul = $('#player-list');
  ul.innerHTML = '';
  for (const id of st.turn_order) {
    const p = pById(id);
    const li = document.createElement('li');
    const isCur = id === st.current_player_id && st.phase !== 'game_over';
    li.className = (isCur ? 'current ' : '') + (st.loser_id === id ? 'loser' : '');
    let badges = '';
    if (p.is_ai) badges += '<span class="badge">電腦</span>';
    if (isCur) badges += '<span class="badge amber">💣 輪到</span>';
    if (st.assigned_ids.includes(id)) badges += '<span class="badge amber">被指定:連出兩張</span>';
    if (p.shield_used) badges += '<span class="badge">護盾已用</span>';
    if (st.loser_id === id) badges += '<span class="badge">💥 出局</span>';
    if (st.winner_ids.includes(id)) badges += '<span class="badge amber">獲勝</span>';
    li.innerHTML = `<div class="pname"><span class="sym" style="color:${color(id)}">${sym(id)}</span>${esc(p.name)}${badges}</div>
      <div class="hp">${hearts(p.hp, st.max_hp)}</div>
      <div class="pcount">手牌 ${p.hand_count}/5 · 技能 ${p.skill_count}/3</div>`;
    ul.appendChild(li);
  }
}

function renderLog(st) {
  const ul = $('#log');
  ul.innerHTML = '';
  for (const m of [...st.log].slice(-10).reverse()) {
    const li = document.createElement('li');
    li.textContent = m;
    ul.appendChild(li);
  }
  if (!$('#hint').textContent && st.log.length) $('#hint').textContent = st.log[st.log.length - 1];
}

function myHandVisible(st) {
  return S.viewer != null && pById(S.viewer) && pById(S.viewer).numbers;
}

function renderHand(st) {
  const cur = pById(st.current_player_id);
  const over = st.phase === 'game_over';
  const me = myHandVisible(st) ? pById(S.viewer) : null;
  const mine = me && me.id === cur.id;

  let info = over ? '遊戲結束' : `輪到【${esc(cur.name)}】`;
  if (!over) {
    if (st.plays_total === 2) {
      info += ` <span class="tag">被指定:第 ${st.plays_total - st.plays_remaining + 1}/2 張(連出兩張)</span>`;
    }
    if (st.skill_used_turn) info += ' <span class="tag">本回合已使用技能牌</span>';
    if (st.double_active) info += ' <span class="tag">雙倍啟動中:下一張數字牌點數×2</span>';
    if (cur.is_ai) info += '(電腦思考中…)';
  }
  $('#turninfo').innerHTML = info;

  const nBox = $('#hand-numbers'), sBox = $('#hand-skills');
  nBox.innerHTML = ''; sBox.innerHTML = '';
  if (!me) {
    $('#cnt-hand').textContent = '手牌 ?/5';
    $('#cnt-skill').textContent = '技能 ?/3';
    nBox.innerHTML = '<span class="empty">(手牌已隱藏)</span>';
    setButtons(false);
    return;
  }
  $('#cnt-hand').textContent = `手牌 ${me.numbers.length + me.skills.length}/${st.limits.hand}`;
  $('#cnt-skill').textContent = `技能 ${me.skills.length}/${st.limits.skills}`;

  me.numbers.forEach((n, i) => {
    const b = document.createElement('div');
    b.className = 'card' + (S.selNum === i ? ' selected' : '');
    b.textContent = n;
    b.title = '數字牌';
    b.addEventListener('click', () => { Sound.play('click'); S.selNum = S.selNum === i ? null : i; render(); });
    nBox.appendChild(b);
  });
  if (!me.skills.length) sBox.innerHTML = '<span class="empty">(沒有技能牌)</span>';
  me.skills.forEach((k, i) => {
    const b = document.createElement('div');
    b.className = 'card skill' + (S.selSkill === i ? ' selected' : '');
    b.textContent = skillZh(k);
    b.title = SKILL_HELP[k];
    b.addEventListener('click', () => { Sound.play('click'); S.selSkill = S.selSkill === i ? null : i; render(); });
    sBox.appendChild(b);
  });
  setButtons(!over && !S.busy && mine && !cur.is_ai);
}

const SKILL_HELP = {
  shield: '護盾:總數達到炸彈值時詢問是否使用(無法主動發動;每位玩家一局最多一次)',
  rewind: '倒退:目前總數 −5(最低 0)',
  redraw: '重抽:從完整牌庫抽一張新牌(數字牌或技能牌),取代這張重抽牌,留在手牌中',
  double: '雙倍:使用後的下一張數字牌點數 ×2(同回合要再出數字牌才有效,例如被指定時)',
  reverse: '反轉:改變出牌方向',
  assign: '指定:選一位其他玩家,他下一回合必須連續出兩張牌',
  fog: '迷霧彈:接下來 3 回合,所有人都看不到目前總數',
};

function setButtons(enabled) {
  // 按鈕在非自己回合時停用;非法操作仍由後端回傳明確提示
  for (const id of ['#btn-play', '#btn-skill']) $(id).disabled = !enabled;
}

function renderModals(st) {
  const cur = pById(st.current_player_id);
  const humansMine = S.viewer != null && S.viewer === cur.id;
  const humans = st.players.filter((p) => !p.is_ai).length;

  // 換人遮蔽
  const needMask = humans >= 2 && !cur.is_ai && st.phase !== 'game_over' && S.unmaskedTurn !== st.turn_count;
  $('#modal-mask').hidden = !needMask;
  if (needMask) {
    $('#mask-title').textContent = `輪到【${cur.name}】`;
    $('#mask-ok').textContent = `我是 ${cur.name},顯示我的手牌`;
  }

  // 護盾詢問
  const shield = st.phase === 'shield_prompt' && humansMine && !needMask;
  $('#modal-shield').hidden = !shield;
  if (shield) {
    $('#shield-text').textContent =
      `總數 ${st.total} 已達到炸彈值 ${st.bomb}。【${cur.name}】持有護盾,是否使用?使用後總數不變(護盾用完即棄置,且你這局不能再使用護盾)。`;
  }

  // 逢十獎勵換牌
  const bonus = st.phase === 'bonus_swap' && humansMine && !needMask;
  $('#modal-bonus').hidden = !bonus;
  if (bonus) {
    const me = pById(S.viewer);
    $('#bonus-new').textContent = st.pending_skill ? skillZh(st.pending_skill) : '?';
    const box = $('#bonus-hand');
    box.innerHTML = '';
    // 數字牌也顯示出來,但不能拿來換技能牌(點了會得到伺服器的明確提示)
    me.numbers.forEach((n, i) => {
      const b = document.createElement('div');
      b.className = 'card' + (S.bonusSel && S.bonusSel.kind === 'number' && S.bonusSel.index === i ? ' selected' : '');
      b.textContent = n;
      b.title = '數字牌(不能丟棄來換技能牌)';
      b.addEventListener('click', () => { S.bonusSel = { kind: 'number', index: i }; render(); });
      box.appendChild(b);
    });
    me.skills.forEach((k, i) => {
      const b = document.createElement('div');
      b.className = 'card skill' + (S.bonusSel && S.bonusSel.kind === 'skill' && S.bonusSel.index === i ? ' selected' : '');
      b.textContent = skillZh(k);
      b.addEventListener('click', () => { S.bonusSel = { kind: 'skill', index: i }; render(); });
      box.appendChild(b);
    });
  } else if (st.phase !== 'bonus_swap') {
    S.bonusSel = null;
  }

  // 結算
  const wait = (S.overAt || 0) - Date.now();
  const over = st.phase === 'game_over' && wait <= 0;
  if (st.phase === 'game_over' && wait > 0) setTimeout(render, wait + 20);
  $('#modal-over').hidden = !over;
  if (over) {
    $('#over-loser').textContent = `💥 血量歸零:${pById(st.loser_id).name}`;
    $('#over-winners').textContent = `獲勝玩家:${st.winner_ids.map((i) => pById(i).name).join('、')}`;
  }
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// ============================================================ 指定對象
function openAssign() {
  const box = $('#assign-targets');
  box.innerHTML = '';
  for (const p of S.st.players) {
    if (p.id === S.viewer) continue;           // 不能指定自己
    const b = document.createElement('button');
    b.textContent = `${sym(p.id)} ${p.name}${p.is_ai ? '(電腦)' : ''}`;
    b.style.borderColor = color(p.id);
    b.addEventListener('click', async () => {
      $('#modal-assign').hidden = true;
      const ok = await doAction({
        type: 'use_skill', player_id: actingPlayerId(), skill_index: S.selSkill, target_id: p.id,
      });
      if (ok) S.selNum = S.selSkill = null;
      render();
    });
    box.appendChild(b);
  }
  $('#modal-assign').hidden = false;
}

// ============================================================ 事件綁定
function bind() {
  $('#btn-start').addEventListener('click', () => { Sound.unlock(); startGame(readSetup()); });
  const mb = $('#btn-mute');
  const paintMute = () => { mb.textContent = Sound.muted ? '🔇 音效關' : '🔊 音效開'; };
  mb.addEventListener('click', () => { Sound.unlock(); Sound.setMuted(!Sound.muted); paintMute(); Sound.play('click'); });
  paintMute();

  $('#btn-play').addEventListener('click', async () => {
    markFlyFrom('#hand-numbers .selected');
    const ok = await doAction({ type: 'play_number', player_id: actingPlayerId(), number_index: S.selNum });
    if (ok) S.selNum = S.selSkill = null;
    render();
  });
  $('#btn-skill').addEventListener('click', async () => {
    const me = S.viewer != null ? pById(S.viewer) : null;
    const skill = me && me.skills && S.selSkill != null ? me.skills[S.selSkill] : null;
    markFlyFrom('#hand-skills .selected');
    if (skill === 'assign') { openAssign(); return; }   // 指定:先選對象
    const ok = await doAction({ type: 'use_skill', player_id: actingPlayerId(), skill_index: S.selSkill });
    if (ok) S.selNum = S.selSkill = null;
    render();
  });
  $('#assign-cancel').addEventListener('click', () => { $('#modal-assign').hidden = true; });

  $('#shield-yes').addEventListener('click', () => doAction({ type: 'shield', player_id: actingPlayerId(), use: true }));
  $('#shield-no').addEventListener('click', () => doAction({ type: 'shield', player_id: actingPlayerId(), use: false }));
  $('#bonus-confirm').addEventListener('click', async () => {
    const sel = S.bonusSel;
    if (!sel) { toast('請先點選一張要換掉的技能牌,或按「放棄獎勵」。'); return; }
    const ok = await doAction({ type: 'bonus_swap', player_id: actingPlayerId(), kind: sel.kind, index: sel.index });
    if (ok) S.bonusSel = null;
    render();
  });
  $('#bonus-skip').addEventListener('click', async () => {
    const ok = await doAction({ type: 'bonus_skip', player_id: actingPlayerId() });
    if (ok) S.bonusSel = null;
    render();
  });

  $('#mask-ok').addEventListener('click', async () => {
    S.unmaskedTurn = S.st.turn_count;
    await syncViewer();
    S.selNum = S.selSkill = null;
    render();
  });

  $('#btn-restart').addEventListener('click', () => {
    if (confirm('確定要放棄這一局並重新開始嗎?')) startGame(S.config);
  });
  $('#over-again').addEventListener('click', () => startGame(S.config));
  $('#over-setup').addEventListener('click', () => {
    clearTimeout(S.aiTimer); S.aiTimer = null; S.gid = null;
    $('#modal-over').hidden = true; $('#game').hidden = true; $('#setup').hidden = false;
    $('#hint').textContent = '';
  });
}

// ============================================================ 3D(失敗不影響遊戲)
async function initScene() {
  const info = $('#three-info');
  try {
    const mod = await import('/static/js/scene.js');
    S.scene = mod.createScene($('#scene'), { color, symbol: sym, appearance: (id) => S.appearances[id] ?? (id % 8) });
    info.textContent = `3D:Three.js r${mod.REVISION}(本機)`;
    if (S.st) S.scene.update(S.st);
  } catch (e) {
    console.error('3D 場景載入失敗', e);
    info.textContent = '3D:未載入';
    const b = $('#banner');
    b.hidden = false;
    b.textContent = '3D 場景未載入(遊戲仍可正常進行)。請在專案資料夾執行 npm install 與 npm run vendor,詳見 README。';
  }
}

buildSetup();
bind();
initScene();
