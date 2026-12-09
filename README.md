# Cast Iron Shoes – Tour 2027 planner (moved)

The planner now lives in **SJAM Tour Perfect**: https://gigperfect.sjamaudio.com/tour/
Its code is in the `mookslayer1/SJAM-Audio-Gig-Perfect` repo (`tour/`), and its data in the shared Gig Perfect Supabase project (table `tour_items`).

This repo's pages now redirect there (old links and contact-card QR codes keep working). It still holds:

- `tools/tourmap/`: draws the phone-sized PNG tour map (used by the scheduled task that emails Lucy the map).
- `supabase/functions/tour-assistant`: the assistant relay, still deployed in the old Supabase project because the Anthropic key is stored there. It now accepts sign-ins from the shared project.

The full previous planner is in this repo's git history.
