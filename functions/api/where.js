// Returns the visitor's approximate location from Cloudflare's IP lookup.
// Used only to pick a default province on the home page; nothing is stored.
export function onRequest({ request }) {
  const cf = request.cf || {};
  return new Response(JSON.stringify({ country: cf.country || null, region: cf.region || null, city: cf.city || null }), {
    headers: { "content-type": "application/json", "cache-control": "private, no-store" },
  });
}
