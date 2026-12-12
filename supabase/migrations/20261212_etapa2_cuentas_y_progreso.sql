-- Lumbrario · Etapa 2: cuentas y progreso (aplicada el 12/12/2026 en el proyecto lumbrario).
-- Datos mínimos: correo (lo guarda Supabase Auth) y un nombre visible opcional. Sin fecha de nacimiento ni fotos.

create table public.profiles (
  id           uuid primary key references auth.users(id) on delete cascade,
  display_name text check (char_length(display_name) <= 30),
  role         text not null default 'lector' check (role in ('lector','editor','admin')),
  created_at   timestamptz not null default now()
);

-- Copia del progreso del dispositivo (guardados, leídos, quiz, racha, cursos) para tenerlo en todos tus dispositivos.
create table public.user_state (
  user_id    uuid primary key references auth.users(id) on delete cascade,
  data       jsonb not null default '{}'::jsonb check (pg_column_size(data) < 524288),
  updated_at timestamptz not null default now()
);

-- Progreso por curso de la Academia (consultable más adelante por el Aula).
create table public.course_progress (
  user_id      uuid not null references auth.users(id) on delete cascade,
  course_id    text not null check (char_length(course_id) <= 80),
  done_items   smallint not null default 0 check (done_items >= 0),
  total_items  smallint not null default 0 check (total_items >= 0),
  quiz         jsonb not null default '{}'::jsonb check (pg_column_size(quiz) < 8192),
  completed_at timestamptz,
  updated_at   timestamptz not null default now(),
  primary key (user_id, course_id)
);

alter table public.profiles        enable row level security;
alter table public.user_state      enable row level security;
alter table public.course_progress enable row level security;

-- Cada persona solo ve y cambia lo suyo.
create policy "perfil: leer el propio"      on public.profiles for select to authenticated using ((select auth.uid()) = id);
create policy "perfil: cambiar el propio"   on public.profiles for update to authenticated using ((select auth.uid()) = id) with check ((select auth.uid()) = id);

create policy "estado: leer el propio"      on public.user_state for select to authenticated using ((select auth.uid()) = user_id);
create policy "estado: crear el propio"     on public.user_state for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "estado: cambiar el propio"   on public.user_state for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "estado: borrar el propio"    on public.user_state for delete to authenticated using ((select auth.uid()) = user_id);

create policy "cursos: leer el propio"      on public.course_progress for select to authenticated using ((select auth.uid()) = user_id);
create policy "cursos: crear el propio"     on public.course_progress for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "cursos: cambiar el propio"   on public.course_progress for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "cursos: borrar el propio"    on public.course_progress for delete to authenticated using ((select auth.uid()) = user_id);

-- El rol no lo puede cambiar el propio usuario: solo el nombre visible.
revoke all on public.profiles from anon, authenticated;
grant select on public.profiles to authenticated;
grant update (display_name) on public.profiles to authenticated;
revoke all on public.user_state, public.course_progress from anon;
grant select, insert, update, delete on public.user_state, public.course_progress to authenticated;

-- Perfil automático al crear la cuenta.
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id) values (new.id) on conflict do nothing;
  return new;
end $$;
revoke execute on function public.handle_new_user() from public, anon, authenticated;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- Marca de tiempo de actualización.
create or replace function public.touch_updated_at() returns trigger
language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;
create trigger user_state_touch before update on public.user_state for each row execute function public.touch_updated_at();
create trigger course_progress_touch before update on public.course_progress for each row execute function public.touch_updated_at();

-- Borrar la cuenta propia y todos sus datos (derecho de supresión).
create or replace function public.delete_my_account() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'Sin sesión'; end if;
  delete from auth.users where id = auth.uid();
end $$;
revoke execute on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
