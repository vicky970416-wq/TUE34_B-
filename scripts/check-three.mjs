// 驗證 Three.js 是否正確安裝並可離線載入。  用法: npm run verify
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, posix, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
let bad = 0;
const ok = (m) => console.log('✓ ' + m);
const no = (m) => { console.error('✗ ' + m); bad++; };
const read = (p) => readFileSync(join(root, ...p.split('/')), 'utf8');

const pinned = JSON.parse(read('package.json')).dependencies.three;
/^\d+\.\d+\.\d+$/.test(pinned) ? ok(`package.json 固定版本:${pinned}(無 ^ 或 ~)`) : no(`版本未固定:"${pinned}"`);

if (existsSync(join(root, 'node_modules', 'three', 'package.json'))) {
  const inst = JSON.parse(read('node_modules/three/package.json')).version;
  inst === pinned ? ok(`node_modules/three 已安裝:${inst}`) : no(`node_modules/three 是 ${inst},應為 ${pinned}`);
} else no('node_modules/three 不存在 → 請執行 npm install');

const vdir = 'static/vendor/three';
if (!existsSync(join(root, vdir, 'VERSION.json'))) {
  no(`${vdir} 尚未建立 → 請執行 npm run vendor`);
} else {
  const meta = JSON.parse(read(`${vdir}/VERSION.json`));
  meta.three === pinned ? ok(`static/vendor 版本:${meta.three}`) : no(`static/vendor 版本 ${meta.three} ≠ ${pinned},請重新執行 npm run vendor`);

  const core = read(`${vdir}/three.module.js`);
  const rev = (core.match(/const REVISION = '(\d+)'/) || [])[1];
  const expectRev = String(Number(pinned.split('.')[1]));
  rev === expectRev ? ok(`核心 REVISION = r${rev}(對應 ${pinned})`) : no(`核心 REVISION r${rev} ≠ r${expectRev}`);

  if (existsSync(join(root, 'node_modules', 'three', 'build', 'three.module.js'))) {
    read('node_modules/three/build/three.module.js') === core ? ok('vendor 核心與 node_modules 內容一致') : no('vendor 核心與 node_modules 不同,請重新執行 npm run vendor');
  }

  for (const a of meta.addons) {
    const p = `${vdir}/addons/${a}`;
    if (!existsSync(join(root, p))) { no(`缺少 addon:${a}`); continue; }
    ok(`addon 存在:${a}`);
    for (const m of read(p).matchAll(/from\s+['"](\.{1,2}\/[^'"]+)['"]/g)) {
      const dep = posix.normalize(posix.join(posix.dirname(a), m[1]));
      existsSync(join(root, vdir, 'addons', ...dep.split('/'))) ? ok(`  相依 addon 存在:${dep}`) : no(`  缺少相依 addon:${dep}`);
    }
  }
}

// 網頁必須從本機載入、不可使用 CDN
const html = read('static/index.html');
const map = JSON.parse(html.match(/<script type="importmap">([\s\S]*?)<\/script>/)[1]).imports;
for (const [k, v] of Object.entries(map)) {
  /^https?:/.test(v) ? no(`import map "${k}" 指向外部網址:${v}`) : ok(`import map "${k}" → ${v}(本機)`);
  const file = v.replace(/^\/static\//, 'static/');
  if (!v.endsWith('/') && !existsSync(join(root, file))) no(`import map 指向的檔案不存在:${file}`);
}
const external = [...(html + read('static/js/main.js') + read('static/js/scene.js') + read('static/css/style.css')).matchAll(/https?:\/\/[^\s"')]+/g)]
  .map((m) => m[0]).filter((u) => !u.includes('w3.org'));
external.length === 0 ? ok('前端程式碼沒有任何外部網址(離線可載入)') : no('發現外部網址:' + external.join(', '));

console.log(bad ? `\n未通過(${bad} 項)` : '\n全部通過:Three.js 已安裝、版本固定、可離線載入。');
process.exit(bad ? 1 : 0);
