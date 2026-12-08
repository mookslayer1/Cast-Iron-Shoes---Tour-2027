// Tour Planner assistant relay – a Cloudflare Worker.
// It checks the caller is signed in to the planner (Supabase), then forwards the
// question to Claude with your Anthropic API key, which never reaches the browser.
//
// Settings (Cloudflare dashboard → your Worker → Settings → Variables and Secrets):
//   ANTHROPIC_API_KEY  (Secret)  your key from console.anthropic.com
//   SUPABASE_URL       (Text)    e.g. https://abcd1234.supabase.co
//   SUPABASE_KEY       (Text)    the project's publishable / anon key
//   ALLOWED_ORIGIN     (Text)    https://mookslayer1.github.io
//   MODEL              (Text, optional) defaults to claude-sonnet-5-5

const MAX_BODY = 300_000;

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const allowed = (env.ALLOWED_ORIGIN || '').split(',').map(s => s.trim()).filter(Boolean);
    const ok = allowed.includes(origin);
    const cors = {
      'Access-Control-Allow-Origin': ok ? origin : (allowed[0] || 'null'),
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'authorization, content-type',
      'Access-Control-Max-Age': '86400',
      'Vary': 'Origin',
    };
    const json = (obj, status = 200) =>
      new Response(JSON.stringify(obj), { status, headers: { ...cors, 'content-type': 'application/json' } });

    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (req.method !== 'POST') return json({ error: { message: 'Use POST' } }, 405);
    if (!ok) return json({ error: { message: 'Origin not allowed' } }, 403);
    if (!env.ANTHROPIC_API_KEY || !env.SUPABASE_URL || !env.SUPABASE_KEY)
      return json({ error: { message: 'Relay is missing its settings' } }, 500);

    // 1. Only signed-in planner users may use the key.
    const token = (req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, '');
    if (!token) return json({ error: { message: 'Not signed in' } }, 401);
    const who = await fetch(env.SUPABASE_URL.replace(/\/$/, '') + '/auth/v1/user', {
      headers: { apikey: env.SUPABASE_KEY, Authorization: 'Bearer ' + token },
    });
    if (!who.ok) return json({ error: { message: 'Sign-in expired' } }, 401);

    // 2. Accept only what the planner sends.
    const raw = await req.text();
    if (raw.length > MAX_BODY) return json({ error: { message: 'Request too large' } }, 413);
    let body;
    try { body = JSON.parse(raw); } catch { return json({ error: { message: 'Bad JSON' } }, 400); }
    const { system, messages, tools } = body || {};
    if (typeof system !== 'string' || !Array.isArray(messages) || messages.length === 0 || messages.length > 60)
      return json({ error: { message: 'Bad request' } }, 400);

    // 3. Ask Claude.
    const r = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'x-api-key': env.ANTHROPIC_API_KEY,
        'anthropic-version': '2023-06-01',
        'content-type': 'application/json',
      },
      body: JSON.stringify({
        model: env.MODEL || 'claude-sonnet-5-5',
        max_tokens: 2500,
        system,
        messages,
        ...(Array.isArray(tools) && tools.length && tools.length <= 8 ? { tools } : {}),
      }),
    });
    return new Response(await r.text(), { status: r.status, headers: { ...cors, 'content-type': 'application/json' } });
  },
};
