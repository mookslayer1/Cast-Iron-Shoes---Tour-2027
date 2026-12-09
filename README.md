# Cast Iron Shoes – Tour 2027 planner

A shared tour planner for a touring band: dates and contacts, places to stay filtered by distance and price, PDF itinerary and contact sheet, and an assistant to talk the tour over with.

- **Site:** plain HTML, hosted on GitHub Pages at https://mookslayer1.github.io/Cast-Iron-Shoes---Tour-2027/
- **Data and sign-in:** Supabase (free tier). Only people you add can sign in; nothing is readable without signing in.
- **Assistant:** a Supabase Edge Function (`supabase/functions/tour-assistant`) relays questions to Claude using the `ANTHROPIC_API_KEY` secret, and only for signed-in users.

No tour data or secrets live in this repo.

## Setup

1. **Supabase**: create a project. Run `supabase/setup.sql` in the SQL Editor, then the private data file you were sent. Under Authentication → Sign In / Providers, turn **off** "Allow new users to sign up". Under Authentication → Users, add each person (email + password, auto-confirm).
2. **Anthropic**: create an API key at console.anthropic.com and set a monthly spend limit.
3. **Edge Function**: deploy `supabase/functions/tour-assistant` (JWT check off – it checks sign-in itself) and add the `ANTHROPIC_API_KEY` secret.
4. **config.js**: fill in the Supabase URL, publishable key and the function's address.
5. **GitHub Pages**: Settings → Pages → Deploy from a branch → `main` / root.
