// V3.0 特效:穩定度儀表、傳炸彈、血量、心跳紅光、飛牌、爆炸/假警報、迷霧雜訊。
// 全部用 DOM + CSS + Web Animations API,不需要外部套件;沒有 3D 也能看到。
const $ = (s) => document.querySelector(s);
const LAMPS = 12;
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const rand = (a, b) => a + Math.random() * (b - a);

let glitchTimer = null;
function glitch(on) {
  const els = [$('#total'), $('#remaining')];
  els.forEach((el) => el.classList.toggle('glitch', on));
  clearInterval(glitchTimer);
  glitchTimer = null;
  if (!on) return;
  const chars = '?#%&@¥0123456789';
  const scramble = () => {
    const pick = () => (Math.random() < 0.6 ? '?' : chars[Math.floor(Math.random() * chars.length)]);
    for (const el of els) { el.textContent = pick() + pick(); el.dataset.text = el.textContent; }
  };
  scramble();
  if (!still()) glitchTimer = setInterval(scramble, 130);
}

export const hearts = (hp, max) => '❤'.repeat(Math.max(0, hp)) + '♡'.repeat(Math.max(0, max - hp));

// 依提示橫幅與頂部列的實際高度往下排,避免互相遮住
function layout() {
  const banner = $('#banner'), bar = $('#topbar');
  bar.style.top = banner.hidden ? '' : `${banner.offsetHeight + 6}px`;
  $('#stability').style.top = `${bar.getBoundingClientRect().bottom + 8}px`;
}
addEventListener('resize', () => { if (!$('#game').hidden) layout(); });

export function renderStability(st, { color, symbol }) {
  layout();
  const over = st.phase === 'game_over';
  const ratio = st.fogged ? 0 : Math.min(st.ratio, 1);
  for (const el of document.querySelectorAll('.barrier')) el.style.width = `${ratio * 46}%`;
  $('#clamp').classList.toggle('fogged', st.fogged);
  if (!st.fogged) $('#remaining').textContent = st.remaining;
  glitch(st.fogged);

  const status = st.fogged ? `訊號干擾(剩 ${st.fog_left} 回合)`
    : st.remaining <= 10 ? '危險' : ratio >= 0.6 ? '警戒' : '穩定';
  $('#stab-status').textContent = status;
  $('#stability').dataset.level = st.fogged ? 'fog' : st.remaining <= 10 ? 'red' : ratio >= 0.6 ? 'amber' : 'green';

  const lamps = $('#lamps');
  if (lamps.children.length !== LAMPS) lamps.innerHTML = '<i></i>'.repeat(LAMPS);
  [...lamps.children].forEach((l, i) => l.classList.toggle('on', i < st.safe_plays));
  $('#safe-count').textContent = `安全出牌 ${st.safe_plays}`;

  // 心跳脈衝:剩 10 以內啟動,越接近跳越快
  const danger = !over && !st.fogged && st.remaining <= 10;
  const v = $('#danger');
  v.hidden = !danger;
  const beat = `${(0.35 + (st.remaining || 0) * 0.09).toFixed(2)}s`;
  v.style.animationDuration = beat;
  $('#stability').style.setProperty('--beat', beat);
  $('#stability').classList.toggle('beating', danger);

  // 傳炸彈列
  const track = $('#bomb-track'), seats = $('#bomb-seats');
  if (track.dataset.game !== st.game_id) {
    track.dataset.game = st.game_id;
    seats.innerHTML = '';
    for (const id of st.turn_order) {
      const d = document.createElement('div');
      d.className = 'seat';
      d.dataset.id = id;
      seats.appendChild(d);
    }
  }
  for (const d of seats.children) {
    const id = Number(d.dataset.id);
    const p = st.players.find((q) => q.id === id);
    d.classList.toggle('current', id === st.current_player_id);
    d.innerHTML = '<b></b><span class="hp"></span>';
    d.querySelector('b').textContent = `${symbol(id)} ${p.name}`;
    d.querySelector('b').style.color = color(id);
    d.querySelector('.hp').textContent = hearts(p.hp, st.max_hp);
  }
  const holder = over ? st.loser_id : st.current_player_id;
  const target = seats.querySelector(`[data-id="${holder}"]`);
  if (target && target.offsetWidth) {
    $('#bomb-icon').style.left = `${target.offsetLeft - seats.scrollLeft + target.offsetWidth / 2}px`;
  }
}

function dots(x, y, { count, colors, spread, size = 8, dur = 800, to = null, rise = 0 }) {
  for (let i = 0; i < count; i++) {
    const d = document.createElement('i');
    d.className = 'dot';
    d.style.cssText = `left:${x}px;top:${y}px;width:${size}px;height:${size}px;background:${colors[i % colors.length]}`;
    $('#fx').appendChild(d);
    const dx = to ? to.x - x + rand(-25, 25) : rand(-spread, spread);
    const dy = to ? to.y - y + rand(-25, 25) : rand(-spread, spread) - rise;
    d.animate(
      [{ transform: 'translate(0,0) scale(1)', opacity: 1 }, { transform: `translate(${dx}px,${dy}px) scale(${rise ? 3 : 0.2})`, opacity: 0 }],
      { duration: dur * rand(0.7, 1.2), easing: 'ease-out', fill: 'forwards' },
    ).onfinish = () => d.remove();
  }
}

// 弧線飛到中央 → 翻面 → 停留 1.2 秒 → 化成光點飛向炸彈
export function flyCard({ front, effect, skill, from }) {
  if (still()) return;
  const el = document.createElement('div');
  el.className = 'fly' + (skill ? ' skill' : '');
  el.innerHTML = '<div class="face front"></div><div class="face back"></div>';
  el.querySelector('.front').textContent = front;
  el.querySelector('.back').textContent = effect;
  $('#fx').appendChild(el);
  const cx = innerWidth / 2, cy = innerHeight * 0.46;
  const sx = from ? from.x - cx : 0, sy = from ? from.y - cy : innerHeight * 0.4;
  const at = (x, y, r, s) => `translate(-50%,-50%) translate(${x}px,${y}px) perspective(700px) rotateY(${r}deg) scale(${s})`;
  el.style.left = `${cx}px`;
  el.style.top = `${cy}px`;
  const total = 2000;
  setTimeout(() => el.classList.add('flipped'), total * 0.25);
  el.animate([
    { offset: 0, transform: at(sx, sy, 0, 0.6), opacity: 1 },
    { offset: 0.1, transform: at(sx * 0.45 + 90, sy * 0.45 - 90, 0, 0.9) },
    { offset: 0.2, transform: at(0, 0, 0, 1) },
    { offset: 0.25, transform: at(0, 0, 90, 1.05) },
    { offset: 0.2501, transform: at(0, 0, -90, 1.05) },   // 側面瞬間換到背面,文字不會左右相反
    { offset: 0.3, transform: at(0, 0, 0, 1.1) },
    { offset: 0.9, transform: at(0, 0, 0, 1.1), opacity: 1 },
    { offset: 1, transform: at(0, -20, 0, 0.2), opacity: 0 },
  ], { duration: total, easing: 'ease-in-out', fill: 'forwards' }).onfinish = () => {
    el.remove();
    const b = ($('#bomb-icon').offsetWidth ? $('#bomb-icon') : $('#stability')).getBoundingClientRect();
    dots(cx, cy, { count: 22, colors: ['#ffd16a', '#fff4d9', '#b9a5ff'], spread: 0, to: { x: b.x + b.width / 2, y: b.y + b.height / 2 }, dur: 600 });
  };
}

function overlay(cls, text, ms) {
  const el = document.createElement('div');
  el.className = cls;
  el.textContent = text;
  $('#fx').appendChild(el);
  setTimeout(() => el.remove(), ms);
}

export function explosion() {
  overlay('whiteflash', '', 800);
  if (still()) return;
  const x = innerWidth / 2, y = innerHeight * 0.45;
  dots(x, y, { count: 26, colors: ['#8b93a0', '#5c6470', '#b6bcc6'], spread: 190, size: 34, dur: 1500, rise: 90 });
  dots(x, y, { count: 40, colors: ['#ffa51e', '#ff4757', '#fff3c4'], spread: 340, dur: 900 });
}

export function fakeBomb() {
  overlay('allclear', '✅ 警報解除', 1600);
  if (!still()) dots(innerWidth / 2, innerHeight * 0.45, { count: 45, colors: ['#ffe27a', '#55dfb0', '#fff'], spread: 260, size: 6 });
}
