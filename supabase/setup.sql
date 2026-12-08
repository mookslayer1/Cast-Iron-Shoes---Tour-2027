-- Tour Planner database setup. Paste into Supabase → SQL Editor → New query → Run.
-- Safe to run more than once.

create table if not exists public.items (
  col        text        not null,          -- 'gigs', 'stays' or 'tour'
  id         text        not null,
  data       jsonb       not null,
  updated_at timestamptz not null default now(),
  updated_by uuid        default auth.uid(),
  primary key (col, id)
);

alter table public.items enable row level security;

-- Only signed-in planner users can read or change anything.
drop policy if exists "signed-in read"   on public.items;
drop policy if exists "signed-in insert" on public.items;
drop policy if exists "signed-in update" on public.items;
drop policy if exists "signed-in delete" on public.items;
create policy "signed-in read"   on public.items for select to authenticated using (true);
create policy "signed-in insert" on public.items for insert to authenticated with check (true);
create policy "signed-in update" on public.items for update to authenticated using (true) with check (true);
create policy "signed-in delete" on public.items for delete to authenticated using (true);

revoke all on public.items from anon;
grant select, insert, update, delete on public.items to authenticated;

-- Live updates between devices.
do $$
begin
  if not exists (select 1 from pg_publication_tables
                 where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'items') then
    alter publication supabase_realtime add table public.items;
  end if;
end $$;
