// 音效:全部用 Web Audio API 即時合成,不需要任何音檔,也不用網路。
let ctx = null, master = null, muted = false;
try { muted = localStorage.getItem('nb_muted') === '1'; } catch (e) { /* 忽略 */ }

function ensure() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    ctx = new AC();
    master = ctx.createGain();
    master.gain.value = muted ? 0 : 0.5;
    master.connect(ctx.destination);
  }
  if (ctx.state === 'suspended') ctx.resume();
  return ctx;
}

function tone({ f = 440, f2 = null, type = 'sine', t = 0, d = 0.15, v = 0.3 }) {
  const c = ensure(); if (!c) return;
  const o = c.createOscillator(), g = c.createGain();
  const t0 = c.currentTime + t;
  o.type = type;
  o.frequency.setValueAtTime(f, t0);
  if (f2) o.frequency.exponentialRampToValueAtTime(f2, t0 + d);
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(v, t0 + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
  o.connect(g); g.connect(master);
  o.start(t0); o.stop(t0 + d + 0.02);
}

function noise({ t = 0, d = 0.6, v = 0.5, freq = 1200 }) {
  const c = ensure(); if (!c) return;
  const len = Math.floor(c.sampleRate * d), buf = c.createBuffer(1, len, c.sampleRate), data = buf.getChannelData(0);
  for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / len);
  const s = c.createBufferSource(); s.buffer = buf;
  const flt = c.createBiquadFilter(); flt.type = 'lowpass';
  const t0 = c.currentTime + t;
  flt.frequency.setValueAtTime(freq, t0);
  flt.frequency.exponentialRampToValueAtTime(80, t0 + d);
  const g = c.createGain(); g.gain.setValueAtTime(v, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
  s.connect(flt); flt.connect(g); g.connect(master);
  s.start(t0);
}

const SFX = {
  click() { tone({ f: 660, f2: 880, type: 'triangle', d: 0.06, v: 0.15 }); },
  turn() { tone({ f: 520, type: 'sine', d: 0.1, v: 0.12 }); tone({ f: 780, type: 'sine', t: 0.08, d: 0.12, v: 0.12 }); },
  number(value = 5, ratio = 0) {
    const f = 300 + value * 45;
    tone({ f, f2: f * 1.5, type: 'square', d: 0.12, v: 0.14 });
    tone({ f: f * 2, type: 'triangle', t: 0.05, d: 0.12, v: 0.1 });
    if (ratio >= 0.8) { tone({ f: 70, f2: 50, d: 0.18, v: 0.45 }); tone({ f: 70, f2: 50, t: 0.22, d: 0.18, v: 0.45 }); }
    else if (ratio >= 0.6) tone({ f: 90, f2: 60, d: 0.15, v: 0.3 });
  },
  skill() { tone({ f: 400, f2: 1200, type: 'sawtooth', d: 0.25, v: 0.12 }); tone({ f: 1200, type: 'sine', t: 0.22, d: 0.2, v: 0.12 }); },
  rewind() { tone({ f: 900, f2: 200, type: 'sawtooth', d: 0.4, v: 0.14 }); },
  double() { tone({ f: 500, type: 'square', d: 0.08, v: 0.12 }); tone({ f: 1000, type: 'square', t: 0.09, d: 0.12, v: 0.12 }); },
  reverse() { tone({ f: 300, f2: 900, type: 'triangle', d: 0.2, v: 0.2 }); tone({ f: 900, f2: 300, type: 'triangle', t: 0.2, d: 0.2, v: 0.2 }); },
  assign() { tone({ f: 880, type: 'square', d: 0.1, v: 0.14 }); tone({ f: 880, type: 'square', t: 0.15, d: 0.1, v: 0.14 }); tone({ f: 660, type: 'square', t: 0.3, d: 0.2, v: 0.14 }); },
  redraw() { for (let i = 0; i < 4; i++) tone({ f: 500 + i * 120, type: 'triangle', t: i * 0.06, d: 0.08, v: 0.14 }); },
  alarm() { for (let i = 0; i < 3; i++) tone({ f: 1000, type: 'square', t: i * 0.18, d: 0.1, v: 0.18 }); },
  shield() { tone({ f: 600, f2: 1500, type: 'sine', d: 0.35, v: 0.25 }); tone({ f: 1800, type: 'sine', t: 0.2, d: 0.4, v: 0.12 }); },
  bonus() { [523, 659, 784, 1047].forEach((f, i) => tone({ f, type: 'triangle', t: i * 0.08, d: 0.2, v: 0.2 })); },
  explosion() { noise({ d: 1.1, v: 0.9, freq: 3000 }); tone({ f: 120, f2: 30, type: 'sawtooth', d: 0.9, v: 0.6 }); },
  win() { [523, 659, 784, 659, 784, 1047].forEach((f, i) => tone({ f, type: 'triangle', t: i * 0.12, d: 0.25, v: 0.22 })); },
  error() { tone({ f: 200, f2: 150, type: 'sawtooth', d: 0.18, v: 0.15 }); },
};

export const Sound = {
  unlock: ensure,
  play(name, ...a) { if (muted) return; try { SFX[name] && SFX[name](...a); } catch (e) { /* 音效失敗不影響遊戲 */ } },
  get muted() { return muted; },
  setMuted(m) {
    muted = m;
    try { localStorage.setItem('nb_muted', m ? '1' : '0'); } catch (e) { /* 忽略 */ }
    if (master) master.gain.value = m ? 0 : 0.5;
  },
  // 依後端事件播放音效
  playEvents(events, st) {
    const ratio = st ? Math.min(st.ratio, 1) : 0;
    for (const e of events) {
      const d = e.data || {};
      switch (e.type) {
        case 'card_played': this.play('number', d.value, st && d.total != null ? Math.min(d.total / st.bomb, 1) : ratio); break;
        case 'skill_used': this.play(d.skill === 'rewind' || d.skill === 'redraw' || d.skill === 'double' || d.skill === 'reverse' || d.skill === 'assign' ? d.skill : 'skill'); break;
        case 'bomb_check': this.play('alarm'); break;
        case 'shield_used': this.play('shield'); break;
        case 'fake_bomb': this.play('shield'); break;
        case 'fog': this.play('redraw'); break;
        case 'bonus_triggered': this.play('bonus'); break;
        case 'explosion': this.play('explosion'); break;
        case 'game_over': setTimeout(() => this.play('win'), 1100); break;
        default: break;
      }
    }
  },
};
