// 把 node_modules/three 的「核心」與「addons」複製到 static/vendor/three/,
// 讓網頁完全從本機載入 Three.js(離線可用,也不需要在 Render 上執行 npm)。
// 核心與 addons 來自同一個 npm 套件,因此版本必然一致;並額外檢查與 package.json 的固定版本相同。
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, posix, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const pinned = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')).dependencies.three;
const threeDir = join(root, 'node_modules', 'three');

// 專案實際使用到的 addons(相對於 three/examples/jsm/)。要新增 addon 就加在這裡再重新執行 npm run vendor。
const ADDONS = ['geometries/RoundedBoxGeometry.js'];

function fail(msg) { console.error('✗ ' + msg); process.exit(1); }

if (!/^\d+\.\d+\.\d+$/.test(pinned)) fail(`package.json 的 three 版本必須是固定版本(例如 0.160.0),目前是 "${pinned}"`);
if (!existsSync(threeDir)) fail('找不到 node_modules/three,請先執行:npm install');
const installed = JSON.parse(readFileSync(join(threeDir, 'package.json'), 'utf8')).version;
if (installed !== pinned) fail(`已安裝的 three 是 ${installed},但 package.json 固定為 ${pinned}。請執行 npm install 後再試。`);

const out = join(root, 'static', 'vendor', 'three');
rmSync(out, { recursive: true, force: true });
mkdirSync(join(out, 'addons'), { recursive: true });

// 核心(r160 的 build/three.module.js 是單一檔案)
cpSync(join(threeDir, 'build', 'three.module.js'), join(out, 'three.module.js'));
if (existsSync(join(threeDir, 'LICENSE'))) cpSync(join(threeDir, 'LICENSE'), join(out, 'LICENSE'));

// addons(含它們以相對路徑 import 的其他 addon 檔案)
const copied = new Set();
function copyAddon(rel) {
  if (copied.has(rel)) return;
  copied.add(rel);
  const src = join(threeDir, 'examples', 'jsm', ...rel.split('/'));
  if (!existsSync(src)) fail(`three@${installed} 的 examples/jsm 裡沒有 ${rel}`);
  const dst = join(out, 'addons', ...rel.split('/'));
  mkdirSync(dirname(dst), { recursive: true });
  cpSync(src, dst);
  const text = readFileSync(src, 'utf8');
  for (const m of text.matchAll(/from\s+['"](\.{1,2}\/[^'"]+)['"]/g)) {
    copyAddon(posix.normalize(posix.join(posix.dirname(rel), m[1])));
  }
}
ADDONS.forEach(copyAddon);

writeFileSync(join(out, 'VERSION.json'), JSON.stringify({ three: installed, addons: [...copied].sort() }, null, 2) + '\n');
console.log(`✓ 已複製 three@${installed} 核心 + ${copied.size} 個 addon 到 static/vendor/three/`);
for (const a of [...copied].sort()) console.log('   addon:', a);
