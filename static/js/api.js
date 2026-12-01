// 與 Flask 後端溝通。前端不決定任何規則結果,只送出操作並顯示回傳狀態。
async function request(method, url, body) {
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (e) {
    throw { code: 'network', message: '無法連線到伺服器,請確認後端(python app.py)正在執行。' };
  }
  let data = null;
  try { data = await res.json(); } catch (e) { /* 非 JSON */ }
  if (!res.ok || !data || data.error) {
    throw (data && data.error) || { code: 'http', message: `伺服器錯誤(HTTP ${res.status})` };
  }
  return data;
}

export const createGame = (body) => request('POST', '/api/games', body);
export const getGame = (id, viewer) =>
  request('GET', `/api/games/${id}${viewer == null ? '' : `?viewer=${viewer}`}`);
export const act = (id, body) => request('POST', `/api/games/${id}/actions`, body);
