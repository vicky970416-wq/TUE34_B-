# 數字炸彈(V3.0)

玩具拆彈控制室風格的《數字炸彈》。Python Flask 後端負責**所有規則判定**,前端(HTML/CSS/JS + Three.js)只送出操作與顯示結果。

> 本階段(V1.0)為「規則完整、可玩」的版本:3D 只有簡單儀表與座位佔位,用來確認 Three.js 串接正常。精緻人偶、動畫、特效、運鏡在後續階段。

## 快速開始

需求:Python 3.10+、Node.js 18+(你的 Node v26 / npm 11 沒問題)、Chrome。

```bash
cd number-bomb

# 1) Python 環境
python3 -m venv .venv
source .venv/bin/activate            # Windows:  .venv\Scripts\activate
pip install -r requirements-dev.txt  # 含 Flask、gunicorn、pytest

# 2) 前端 Three.js(本機 npm,固定版本)
npm install
npm run vendor                       # 複製核心 + addons 到 static/vendor/three/
npm run verify                       # 驗證安裝成功、版本一致、可離線載入

# 3) 啟動
python app.py                        # 開啟 http://127.0.0.1:5000
```

沒做第 2 步也能玩:3D 場景會顯示「未載入」提示,2D 介面與全部規則照常運作。

## Three.js:本機安裝與離線載入

- **版本固定為 `0.160.0`**:`package.json` 寫死(沒有 `^`/`~`),`.npmrc` 設 `save-exact=true`。
- 核心與 addons 來自**同一個 npm 套件**,版本必然相同。`npm run vendor` 會把
  `node_modules/three/build/three.module.js`(核心)與專案用到的 addon(目前是 `RoundedBoxGeometry`,及其相依檔案)
  複製到 `static/vendor/three/`,並寫入 `VERSION.json`。
- 網頁用 import map 指向 `/static/vendor/three/...`,**不使用任何 CDN**,字型也用系統字型,所以斷網後仍可載入。

**確認安裝成功(三種方式)**
1. `npm ls three` → 應顯示 `three@0.160.0`。
2. `npm run verify` → 全部 ✓,最後一行「全部通過」。它會檢查:版本固定、`node_modules` 與 `static/vendor` 版本一致、核心 `REVISION` 與版本對應、addons 與其相依檔案齊全、import map 不指向外部網址、前端程式碼沒有外部網址。
3. 開啟遊戲頁面,左下角應顯示「3D:Three.js r160(本機)」;DevTools → Network 只會看到對 `127.0.0.1` 的請求。

**離線驗證**:先完成 `npm install && npm run vendor`,關閉 Wi‑Fi,再 `python app.py` 並開啟頁面,3D 場景仍應正常顯示。

**新增 addon**:把檔名加到 `scripts/vendor-three.mjs` 的 `ADDONS` 陣列,再執行 `npm run vendor`。
**升級 Three.js**:同時改 `package.json` 的版本 → `npm install` → `npm run vendor` → `npm run verify`。注意 r171 起核心拆成 `three.module.js` + `three.core.js`,屆時要調整 vendor 腳本。
`static/vendor/` 請**一起提交**到 git(Render 才不需要執行 npm);`package-lock.json` 在第一次 `npm install` 後也請一起提交。

## 測試

```bash
python -m pytest -v                  # 建議
python tests/run_tests.py            # 沒有 pytest 時的備援執行器(同一批測試)
python -m game.simulate 100 2024     # 全電腦整局模擬:100 局(前 20 局固定 8 人)
```

測試涵蓋:六種技能、逢十獎勵(未滿/已滿換牌/放棄)、護盾單次限制、指定自由選人與三種兩張牌組合、倒退後爆炸判定、補牌順序、3 人與 8 人開局、抽牌分布(10,000 次)與種子重現、整局模擬(≥100 局)並逐步檢查「手牌 ≤5、技能牌 ≤3」,以及 Flask API(建局驗證、手牌隱藏、非法操作提示、整局流程)。

## 專案結構

```
app.py                Flask 應用(物件名稱 app),JSON API
game/deck.py          無限牌庫(可傳入種子)
game/rules.py         規則引擎(所有判定)
game/state.py         狀態、序列化、手牌隱藏
game/ai.py            規則式電腦玩家(不使用任何 AI API)
game/simulate.py      整局模擬
static/               index.html、css、js(main.js / api.js / scene.js)、vendor/three/
tests/                pytest 測試 + 備援執行器
scripts/              vendor-three.mjs、check-three.mjs
original/             原始 Python 檔案(原樣保存,未修改)
render.yaml, requirements.txt, package.json
```

## API(JSON)

| 方法 | 路徑 | 說明 |
|---|---|---|
| POST | `/api/games` | `{players:[{name,is_ai}], bomb, seed?}` 建局 |
| GET | `/api/games/<id>?viewer=<玩家id>` | 取得狀態(只含 viewer 的手牌) |
| POST | `/api/games/<id>/actions` | `type`: `play_number` `use_skill`(指定需 `target_id`)`shield` `bonus_swap`(`kind:"skill"`)`bonus_skip` `ai_step` |

回應皆為 `{state, events}`;`events` 是本次操作的事件列表(供之後動畫使用),錯誤為 `{error:{code,message}}`(HTTP 400)。
`viewer` 參數讓伺服器隱藏其他玩家手牌,日後擴充多人連線時可沿用。

## 目前採用的規則(V1.0 規則修正版)

**回合**:一般回合只能出**一張牌**(數字牌或技能牌擇一),出完回合立即結束。被指定的玩家例外,必須連出兩張(數字+數字、數字+技能、技能+數字;**不可技能+技能**),兩張都完成才換人,依原方向輪到下一位。
**手牌**:合計最多 5 張、技能牌最多 3 張。每張牌的處理順序:效果 → 爆炸判定 → 護盾 → 逢十獎勵 → **最後才補牌**。只有打出數字牌才補一張數字牌,且補到手牌 5 張為止;使用技能不補牌。
**護盾**:只能在爆炸判定時被詢問;每位玩家一局最多成功使用一次;成功後立即棄置、總數**不變**,若總數是 10 的倍數**仍觸發逢十獎勵**;已用過護盾的玩家不會再抽到護盾(重抽其他技能牌)。護盾不占技能額度。
**逢十獎勵**:總數變成 10 的倍數(0 不算)時觸發,打出數字牌、倒退、護盾成功後都會。技能牌 <3 張直接取得;已有 3 張時先看到新牌,可選擇換掉一張**技能牌**或**放棄**。不能丟數字牌來換。
**爆炸判定**:打出數字牌後、使用倒退後都會判定(≥ 炸彈值)。
**血量(V3.0)**:每人 3 血。引爆扣 1 血、總數歸零、該玩家回合結束;第一位血量歸零的玩家輸,其餘人全部獲勝。
**假炸彈(V3.0)**:引爆時有 20% 機率是假警報,不扣血,總數一樣歸零。
**迷霧彈(V3.0)**:新技能牌,接下來 3 回合所有人(含電腦)看不到目前總數;觸發引爆判定時迷霧提早散去。
**技能**:倒退 −5(最低 0);重抽:從完整牌庫(數字 40 : 技能 17)抽一張新牌取代重抽牌,留在手牌;雙倍:只加倍使用後的下一張數字牌(同回合還有數字牌要出才有效,例如被指定時);反轉:改變方向(指定回合中的反轉從下一位玩家起生效);指定:自由選任一位**其他**玩家,重複被指定不累積。
**其他**:開局隨機決定出牌順序;模式為「單人 vs 電腦」或「同機輪流」(≥2 位真人自動啟用換人遮蔽)。

## 部署到 Render

1. 把整個專案(**含 `static/vendor/`**)推到 GitHub。
2. Render → New → Blueprint(讀取 `render.yaml`),或 New Web Service:
   - Build Command:`pip install -r requirements.txt`
   - Start Command:`gunicorn app:app --workers 1 --threads 8 --bind 0.0.0.0:$PORT`
3. **務必單一 worker**:牌局存在伺服器記憶體,多個 worker 會讓請求找不到牌局。
4. 免費方案閒置休眠或重新部署後,進行中的牌局會遺失(畫面會提示重新開始)。

Windows 本機請用 `python app.py`(gunicorn 不支援 Windows)。

## 已知限制(V1.0)

- 牌局存在記憶體,重啟即消失;最多同時保留 200 局。
- 3D 僅為佔位場景;沒有動畫、特效、運鏡,也沒有「跳過動畫」(尚無動畫可跳過)。
