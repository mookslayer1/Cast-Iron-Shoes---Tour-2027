// Tour Planner assistant relay – a Supabase Edge Function.
// Checks the caller is signed in to the planner, then forwards the question to Claude
// using the ANTHROPIC_API_KEY secret, which never reaches the browser.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const ALLOWED = ["https://gigperfect.sjamaudio.com", "https://tourperfect.sjamaudio.com", "https://mookslayer1.github.io"];
// Sign-ins now live in the shared SJAM Gig Perfect project.
const AUTH_BASE = "https://bkiitzmtlcudcbqzeyom.supabase.co";
const AUTH_KEY = "sb_publishable_pydbPczNoCEW4UWUIEuBYQ_SzGF2oTz";
const MAX_BODY = 300_000;

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("Origin") || "";
  const ok = ALLOWED.includes(origin);
  const cors = {
    "Access-Control-Allow-Origin": ok ? origin : ALLOWED[0],
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "authorization, content-type, apikey, x-client-info",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
  };
  const json = (obj: unknown, status = 200) =>
    new Response(JSON.stringify(obj), { status, headers: { ...cors, "content-type": "application/json" } });

  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (req.method !== "POST") return json({ error: { message: "Use POST" } }, 405);
  if (!ok) return json({ error: { message: "Origin not allowed" } }, 403);

  const key = Deno.env.get("ANTHROPIC_API_KEY");
  if (!key) return json({ error: { message: "The assistant's API key hasn't been added yet" } }, 500);

  // Only signed-in planner users may use the key.
  const token = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  if (!token) return json({ error: { message: "Not signed in" } }, 401);
  const who = await fetch(AUTH_BASE + "/auth/v1/user", {
    headers: { apikey: AUTH_KEY, Authorization: "Bearer " + token },
  });
  if (!who.ok) return json({ error: { message: "Sign-in expired" } }, 401);

  const raw = await req.text();
  if (raw.length > MAX_BODY) return json({ error: { message: "Request too large" } }, 413);
  let body: { system?: unknown; messages?: unknown; tools?: unknown };
  try { body = JSON.parse(raw); } catch { return json({ error: { message: "Bad JSON" } }, 400); }
  const { system, messages, tools } = body || {};
  if (typeof system !== "string" || !Array.isArray(messages) || messages.length === 0 || messages.length > 60) {
    return json({ error: { message: "Bad request" } }, 400);
  }

  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({
      model: Deno.env.get("ANTHROPIC_MODEL") || "claude-sonnet-5-5",
      max_tokens: 2500,
      system,
      messages,
      ...(Array.isArray(tools) && tools.length && tools.length <= 8 ? { tools } : {}),
    }),
  });
  return new Response(await r.text(), { status: r.status, headers: { ...cors, "content-type": "application/json" } });
});
