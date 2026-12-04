// Cloudflare Worker: serves public/ as static assets, plus /api/where.
// /api/where returns the visitor's approximate location from Cloudflare's IP lookup.
// Used only to pick a default province on the home page; nothing is stored.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/where") {
      const cf = request.cf || {};
      return new Response(JSON.stringify({ country: cf.country || null, region: cf.region || null, city: cf.city || null }), {
        headers: { "content-type": "application/json", "cache-control": "private, no-store" },
      });
    }
    return env.ASSETS.fetch(request);
  },
};
