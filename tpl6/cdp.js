// 最小 CDP 驱动：启动无头 Edge、执行页面里的 JS、截图。
// 用法：node cdp.js <url> <outdir> <script.js>
//   script.js 里可以 export 一个 async (api)=>{}，api 提供 eval / shot / sleep
const { spawn } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const PORT = 9300 + Math.floor(Math.random() * 60);

const url = process.argv[2];
const outdir = process.argv[3] || '.';
const scriptPath = process.argv[4];

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

async function main() {
  /* profile 固定放项目里、每次跑之前清一次：以前用 os.tmpdir()+mkdtemp，
     timeout 杀进程时 finally 没跑，C 盘 Temp 里留下好几个几百 MB 的 profile 把盘塞满。 */
  const udd = process.env.CDP_UDD || path.join(__dirname, '..', '_probe', '.edgeprof');
  try { fs.rmSync(udd, { recursive: true, force: true }); } catch (e) { }
  const proc = spawn(EDGE, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
    '--disable-features=Translate,BackForwardCache',
    '--allow-file-access-from-files',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${udd}`,
    '--window-size=1400,950', url,
  ], { stdio: 'ignore' });

  let list = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/list`);
      list = await r.json();
      if (list.some(t => t.type === 'page' && t.webSocketDebuggerUrl)) break;
    } catch (e) { }
  }
  const page = (list || []).find(t => t.type === 'page' && t.webSocketDebuggerUrl);
  if (!page) { console.error('no page target'); proc.kill(); process.exit(2); }

  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0;
  const pend = new Map();
  const evH = [];
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pend.has(m.id)) {
      const { res, rej } = pend.get(m.id); pend.delete(m.id);
      m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    } else if (m.method) {
      evH.forEach((f) => { try { f(m); } catch (e) { } });
    }
  };
  const send = (method, params) => new Promise((res, rej) => {
    const i = ++id; pend.set(i, { res, rej });
    ws.send(JSON.stringify({ id: i, method, params }));
  });

  await send('Runtime.enable');
  await send('Page.enable');

  const api = {
    sleep,
    send,                       // 原始 CDP：需要真实鼠标/键盘输入时用
    onEvent(f) { evH.push(f); },
    async eval(expr) {
      const r = await send('Runtime.evaluate', {
        expression: expr, returnByValue: true, awaitPromise: true, userGesture: true,
      });
      if (r.exceptionDetails) return { __err: r.exceptionDetails.exception && r.exceptionDetails.exception.description || JSON.stringify(r.exceptionDetails) };
      return r.result.value;
    },
    async shot(name) {
      const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
      const fp = path.join(outdir, name.endsWith('.png') ? name : name + '.png');
      fs.writeFileSync(fp, Buffer.from(r.data, 'base64'));
      return fp;
    },
  };

  try {
    const mod = require(path.resolve(scriptPath));
    await mod(api);
  } catch (e) {
    console.error('script error:', e && e.stack || e);
  } finally {
    try { ws.close(); } catch (e) { }
    proc.kill();
    await sleep(300);
    try { fs.rmSync(udd, { recursive: true, force: true }); } catch (e) { }
  }
}
main();
