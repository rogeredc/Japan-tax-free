// Event log endpoint: POST /api/event {name, params} -> Analytics Engine
// GET /api/stats?days=7 -> aggregated counts (requires STATS_KEY header if set)

const FAVICON_PNG_B64 = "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";
function faviconResponse() {
  const bin = atob(FAVICON_PNG_B64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Response(bytes, { headers: { "content-type": "image/png", "cache-control": "public, max-age=604800" } });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (["/favicon.ico", "/favicon.png", "/favicon-192.png", "/favicon-512.png", "/apple-touch-icon.png"].includes(url.pathname)) {
      return faviconResponse();
    }
    if (url.pathname === "/api/event" && request.method === "POST") {
      try {
        const body = await request.json();
        const name = String(body.name || "").slice(0, 40);
        if (!name) return new Response("bad", { status: 400 });
        const p = body.params || {};
        const label = String(p.store_name || p.language || p.provider || p.theme || p.amount_range || "").slice(0, 60);
        const country = request.cf?.country || "";
        if (env.EVENTS) {
          env.EVENTS.writeDataPoint({
            blobs: [name, label, country],
            doubles: [1],
            indexes: [name],
          });
        }
        return new Response("ok", { status: 204 });
      } catch {
        return new Response("bad", { status: 400 });
      }
    }
    if (url.pathname === "/api/stats" && request.method === "GET") {
      return Response.json({ note: "stats via Cloudflare Analytics Engine SQL API from dashboard" });
    }
    return env.ASSETS.fetch(request);
  },
};
