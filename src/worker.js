// Event log endpoint: POST /api/event {name, params} -> Analytics Engine
// GET /api/stats?days=7 -> aggregated counts (requires STATS_KEY header if set)
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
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
