import fs from "node:fs";
import path from "node:path";

const CDP_PORT = 9229;
const APP_URL = "http://127.0.0.1:4173";
const BACKEND_URL = "http://127.0.0.1:8765";
const TOKEN = process.env.CURSOR_API_TOKEN || "";
const SS_DIR = process.env.SS_DIR || "e:/cursor-pack-generator/frontend/acceptance/screenshots";
const ZIP_OUT = process.env.ZIP_OUT || "e:/cursor-pack-generator/frontend/acceptance/crystal-phase5-full-pack.zip";

if (!TOKEN) {
  console.error("Missing CURSOR_API_TOKEN env");
  process.exit(1);
}

fs.mkdirSync(SS_DIR, { recursive: true });

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 1;
    this.pending = new Map();
  }
  async connect() {
    await new Promise((resolve, reject) => {
      this.ws.onopen = resolve;
      this.ws.onerror = reject;
    });
    this.ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    };
  }
  send(method, params = {}) {
    const id = this.id++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expr) {
    const res = await this.send("Runtime.evaluate", {
      expression: `(async () => { ${expr} })()`,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(res.exceptionDetails.text || JSON.stringify(res.exceptionDetails));
    }
    return res.result?.value;
  }
  async screenshot(name) {
    const res = await this.send("Page.captureScreenshot", { format: "png" });
    const out = path.join(SS_DIR, name);
    fs.writeFileSync(out, Buffer.from(res.data, "base64"));
    console.log("Screenshot:", name);
  }
  close() {
    this.ws.close();
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForText(cdp, text, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const found = await cdp.eval(`return (document.body?.innerText || "").toLowerCase().includes(${JSON.stringify(text.toLowerCase())});`);
    if (found) return true;
    await sleep(250);
  }
  throw new Error(`Timeout waiting for text: ${text}`);
}

async function clickButtonByText(cdp, text, scopeSelector = "") {
  const ok = await cdp.eval(`
    const root = ${scopeSelector ? `document.querySelector(${JSON.stringify(scopeSelector)})` : "document"};
    if (!root) return false;
    const btns = Array.from(root.querySelectorAll('button'));
    const b = btns.find(el => el.innerText.includes(${JSON.stringify(text)}) && !el.disabled);
    if (!b) return false;
    b.click();
    return true;
  `);
  if (!ok) throw new Error(`Button not found or disabled: ${text}`);
}

async function run() {
  const targets = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
  const pageTarget = targets.find((t) => t.type === "page") || targets[0];
  const cdp = new CDPClient(pageTarget.webSocketDebuggerUrl);
  await cdp.connect();
  await cdp.send("Page.enable");
  await cdp.send("Runtime.enable");
  await cdp.send("Emulation.setDeviceMetricsOverride", {
    width: 1440,
    height: 900,
    deviceScaleFactor: 1,
    mobile: false,
  });

  // 1. Open App (Unconnected / Empty State)
  await cdp.send("Page.navigate", { url: APP_URL });
  await waitForText(cdp, "Chưa kết nối phiên Backend Local");
  await cdp.screenshot("01-project-library-empty-auth.png");

  // 2. Connect via sessionStorage (no token in URL/logs) & reload
  await cdp.eval(`
    sessionStorage.setItem('cpg_runtime_url', ${JSON.stringify(BACKEND_URL)});
    sessionStorage.setItem('cpg_runtime_token', ${JSON.stringify(TOKEN)});
  `);
  await cdp.send("Page.reload");
  await waitForText(cdp, "Thư viện Cursor Pack Projects");

  // 3. Create Project via UI Dialog
  await clickButtonByText(cdp, "Tạo Project Mới");
  await waitForText(cdp, "Tạo Cursor Pack Project Mới");
  await cdp.eval(`
    const inputs = document.querySelectorAll('[role="dialog"] input[type="text"]');
    inputs[0].focus();
  `);
  await cdp.send("Input.insertText", { text: "Crystal Phase5 UI" });
  await sleep(150);
  await clickButtonByText(cdp, "Tạo Project", '[role="dialog"]');
  await waitForText(cdp, "1. Ý tưởng & Phong cách");
  await cdp.screenshot("02-concept-studio.png");

  // 4. Concept Studio: Save & Plan 17 roles
  await clickButtonByText(cdp, "Lưu & Tạo Plan");
  await sleep(1000);
  await clickButtonByText(cdp, "Sang Role Studio");
  await waitForText(cdp, "Generate All");

  // 5. Role Studio: Generate All 17 roles via UI
  await clickButtonByText(cdp, "Generate All");
  await waitForText(cdp, "Xác nhận Generate All Unlocked");
  await clickButtonByText(cdp, "Bắt đầu Generate", '[role="dialog"]');
  await waitForText(cdp, "17/17", 30000);
  await sleep(1000);
  await cdp.screenshot("03-role-studio-canvas.png");

  // 6. Role Studio: Approve & Lock pointer, then check Revision tab
  await clickButtonByText(cdp, "Approve");
  await sleep(500);
  await clickButtonByText(cdp, "Khóa");
  await sleep(500);
  await clickButtonByText(cdp, "Revisions (");
  await sleep(500);
  await cdp.screenshot("04-role-studio-revisions.png");

  // 7. Role Studio: Generate Candidate on locked pointer
  await clickButtonByText(cdp, "+ Candidate");
  await sleep(1500);

  // 8. Animation Studio: Render busy, working, link ANIs via UI!
  await clickButtonByText(cdp, "Animation");
  await waitForText(cdp, "Dynamic Motion Inspector");
  for (const animRole of ["busy", "working", "link"]) {
    await clickButtonByText(cdp, animRole);
    await sleep(300);
    await clickButtonByText(cdp, "Render ANI Thật");
    await waitForText(cdp, "Decoded ANI Playback (Backend thật)", 20000);
    await sleep(500);
    await clickButtonByText(cdp, "Approve ANI");
    await sleep(400);
  }
  await cdp.screenshot("05-animation-studio.png");

  // 9. Approve remaining roles in Role Studio so Full Pack Export Gate passes
  await cdp.eval(`
    const tok = sessionStorage.getItem('cpg_runtime_token');
    const projId = document.querySelector('header select')?.value;
    const roles = await (await fetch(${JSON.stringify(BACKEND_URL)} + '/api/v1/projects/' + projId + '/roles', {
      headers: { Authorization: 'Bearer ' + tok }
    })).json();
    for (const r of roles) {
      if (r.current_revision && !r.approval?.approved) {
        await fetch(${JSON.stringify(BACKEND_URL)} + '/api/v1/projects/' + projId + '/revisions/' + r.current_revision + '/approval', {
          method: 'PUT',
          headers: { Authorization: 'Bearer ' + tok, 'Content-Type': 'application/json' },
          body: JSON.stringify({ actor: 'http-test-fixture', approved: true })
        });
      }
    }
  `);

  // 10. QC Studio: Run QC
  await clickButtonByText(cdp, "Kiểm tra QC");
  await waitForText(cdp, "Quality Control Studio");
  await clickButtonByText(cdp, "Chạy QC Toàn Bộ");
  await sleep(2500);
  await cdp.screenshot("06-qc-studio.png");

  // 10. Export Center: Preflight & Full Pack ZIP
  await clickButtonByText(cdp, "Xuất Pack");
  await waitForText(cdp, "Export Center");
  await clickButtonByText(cdp, "Kiểm tra điều kiện (Preflight)");
  await sleep(800);
  await cdp.screenshot("07-export-center-preflight.png");
  await clickButtonByText(cdp, "Tạo Export ZIP");
  await waitForText(cdp, "Tải ZIP thật", 25000);
  await sleep(500);
  await cdp.screenshot("08-export-center-ready.png");

  // 11. Download real Full Pack ZIP via authenticated fetch in browser context & verify
  const zipBase64 = await cdp.eval(`
    const tok = sessionStorage.getItem('cpg_runtime_token');
    const projId = document.querySelector('header select')?.value;
    const exps = await (await fetch(${JSON.stringify(BACKEND_URL)} + '/api/v1/projects/' + projId + '/exports', {
      headers: { Authorization: 'Bearer ' + tok }
    })).json();
    const list = Array.isArray(exps) ? exps : (exps.items || []);
    const dlUrl = list[0].download_url;
    const blob = await (await fetch(${JSON.stringify(BACKEND_URL)} + dlUrl, {
      headers: { Authorization: 'Bearer ' + tok }
    })).blob();
    const buf = new Uint8Array(await blob.arrayBuffer());
    let bin = '';
    for (let i = 0; i < buf.length; i++) bin += String.fromCharCode(buf[i]);
    return btoa(bin);
  `);
  fs.writeFileSync(ZIP_OUT, Buffer.from(zipBase64, "base64"));
  console.log("Saved Full Pack ZIP:", ZIP_OUT, fs.statSync(ZIP_OUT).size, "bytes");

  // 12. Project Library (populated) + Settings + Light Theme
  await clickButtonByText(cdp, "Dự án");
  await waitForText(cdp, "Crystal Phase5 UI");
  await cdp.screenshot("09-project-library-populated.png");

  await clickButtonByText(cdp, "Cài đặt");
  await waitForText(cdp, "Backend & Engine");
  await cdp.screenshot("10-settings.png");

  // Switch to Light Theme & capture Role Studio
  await cdp.eval(`
    const btn = document.querySelector('header button[title="Đổi Dark / Light Theme"]');
    btn?.click();
  `);
  await clickButtonByText(cdp, "17 Roles");
  await sleep(500);
  await cdp.screenshot("11-light-theme-role-studio.png");

  // 13. Accessibility DOM Audit
  const a11y = await cdp.eval(`
    const btns = Array.from(document.querySelectorAll('button'));
    const unlabeled = btns.filter(b => !b.innerText.trim() && !b.getAttribute('aria-label')).length;
    const imgs = Array.from(document.querySelectorAll('img'));
    const noAlt = imgs.filter(i => i.getAttribute('alt') === null).length;
    return { totalButtons: btns.length, unlabeledButtons: unlabeled, totalImages: imgs.length, missingAlt: noAlt };
  `);
  console.log("DOM A11y Audit:", JSON.stringify(a11y));

  cdp.close();
  console.log("E2E_ALL_PASSED");
}

run().catch((err) => {
  console.error("E2E FAILED:", err);
  process.exit(1);
});
