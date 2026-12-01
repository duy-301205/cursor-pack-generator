import fs from "node:fs";

const CDP_PORT = 9230;
const APP_URL = "http://127.0.0.1:8765";
const SS_OUT = "e:/cursor-pack-generator/frontend/acceptance/screenshots/12-local-web-auto-auth.png";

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
  async screenshot(outPath) {
    const res = await this.send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(outPath, Buffer.from(res.data, "base64"));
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
  const bodyText = await cdp.eval(`return document.body?.innerText || "";`);
  throw new Error(`Timeout waiting for text: ${text} | BODY: ${bodyText.slice(0, 300)}`);
}

async function run() {
  // 1. Verify Security: Cross-site bootstrap & unauthenticated API MUST be rejected!
  const crossSite = await fetch(`${APP_URL}/local-auth/bootstrap`, {
    method: "POST",
    headers: { Origin: "https://evil.com", "Sec-Fetch-Site": "cross-site" },
  });
  if (crossSite.status !== 403) throw new Error(`Expected 403 for cross-site bootstrap, got ${crossSite.status}`);
  const unauthApi = await fetch(`${APP_URL}/api/v1/projects`);
  if (unauthApi.status !== 401) throw new Error(`Expected 401 for unauth API, got ${unauthApi.status}`);
  console.log("Security checks PASS: cross-site bootstrap=403, unauth API=401");

  // 2. Open Unified Local Web App in real Chrome (ZERO manual token!)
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

  await cdp.send("Page.navigate", { url: APP_URL });
  await waitForText(cdp, "Thư viện Cursor Pack Projects");
  await waitForText(cdp, "API v1 Sẵn sàng");
  console.log("Auto-auth Local Web PASS: Landed on Project Library with API v1 ready!");

  // 3. Verify SPA fallback on deep route reload (e.g. /roles)
  await cdp.send("Page.navigate", { url: `${APP_URL}/roles` });
  await waitForText(cdp, "API v1 Sẵn sàng");
  console.log("SPA fallback PASS");

  // 4. Create a second concept ('pixel' family) via UI
  await cdp.eval(`document.querySelectorAll('button').forEach(b => { if (b.innerText.includes('Tạo Project Mới')) b.click(); });`);
  await waitForText(cdp, "Tạo Cursor Pack Project Mới");
  await cdp.eval(`
    const dlg = document.querySelector('[role="dialog"]');
    dlg.querySelector('input[type="text"]').focus();
  `);
  await cdp.send("Input.insertText", { text: "Pixel Local Web" });
  await cdp.eval(`
    const dlg = document.querySelector('[role="dialog"]');
    const sel = dlg.querySelector('select');
    sel.value = 'pixel';
    sel.dispatchEvent(new Event('change', { bubbles: true }));
    Array.from(dlg.querySelectorAll('button')).find(b => b.innerText.includes('Tạo Project')).click();
  `);
  await waitForText(cdp, "1. Ý tưởng & Phong cách");
  await cdp.screenshot(SS_OUT);
  console.log("Multi-concept (pixel) created via Unified Local Web PASS");

  cdp.close();
}

run().catch((err) => {
  console.error("LOCAL WEB E2E FAILED:", err);
  process.exit(1);
});
