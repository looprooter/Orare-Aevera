import http from "node:http";

function fetchJson(url) {
  return new Promise((resolve, reject) => {
    http
      .get(url, (res) => {
        let body = "";
        res.on("data", (c) => (body += c));
        res.on("end", () => resolve(JSON.parse(body)));
      })
      .on("error", reject);
  });
}

function cdpEvaluate(wsUrl, expression) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let step = 0;
    ws.addEventListener("open", () => {
      ws.send(JSON.stringify({ id: 1, method: "Runtime.enable" }));
    });
    ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(String(ev.data));
      if (step === 0 && msg.id === 1) {
        step = 1;
        ws.send(
          JSON.stringify({
            id: 2,
            method: "Runtime.evaluate",
            params: { expression, awaitPromise: true, returnByValue: true },
          }),
        );
      } else if (msg.id === 2) {
        ws.close();
        resolve(msg.result?.result?.value ?? msg);
      }
    });
    ws.addEventListener("error", reject);
    setTimeout(() => reject(new Error("CDP timeout")), 20000);
  });
}

const expr = String.raw`
(async () => {
  const bundleUrl = [...document.scripts].map((s) => s.src).find((u) => u.includes("entry-"));
  const htmlUrl = location.origin + "/";
  const indexProbe = await fetch(htmlUrl, { cache: "no-store" });
  const indexHtml = await indexProbe.text();
  const indexShaBuf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(indexHtml));
  const indexSha256 = [...new Uint8Array(indexShaBuf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  const bundleResp = await fetch(bundleUrl, { cache: "no-store" });
  const bundleText = await bundleResp.text();
  const bundleShaBuf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(bundleText));
  const bundleSha256 = [...new Uint8Array(bundleShaBuf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return {
    indexUrl: htmlUrl,
    indexStatus: indexProbe.status,
    indexSize: indexHtml.length,
    indexSha256,
    bundleUrl,
    bundleSize: bundleText.length,
    bundleSha256,
    indexReferencesBundle: indexHtml.includes(bundleUrl.split("/").pop()),
  };
})()
`;

const targets = await fetchJson("http://127.0.0.1:9222/json/list");
const page = targets.find((t) => t.type === "page");
const result = await cdpEvaluate(page.webSocketDebuggerUrl, expr);
console.log(JSON.stringify(result, null, 2));
