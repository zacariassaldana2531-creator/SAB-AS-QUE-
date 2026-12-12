-- Prueba de permisos (RLS). Ejecutar en el editor SQL de Supabase o con la herramienta execute_sql.
-- Todo ocurre en un bloque que termina con un error a propósito: así no queda ningún dato de prueba.
-- Resultado esperado (12/12/2026):
-- perfiles_visibles=1 estados_ajenos_visibles=0 cursos_ajenos_visibles=0 ve_su_estado=1 update_ajeno=0 delete_ajeno=0
-- insert_ajeno=bloqueado cambiar_rol=bloqueado cambiar_nombre=1 upsert_propio=1 cuenta_tras_borrar=0 datos_tras_borrar=0
-- otra_cuenta_intacta=1 anon=bloqueado
do $$
declare res text := ''; n int;
begin
  insert into auth.users (id, email, aud, role, instance_id) values
   ('11111111-1111-1111-1111-111111111111','a@prueba.test','authenticated','authenticated','00000000-0000-0000-0000-000000000000'),
   ('22222222-2222-2222-2222-222222222222','b@prueba.test','authenticated','authenticated','00000000-0000-0000-0000-000000000000');
  insert into public.user_state(user_id,data) values ('22222222-2222-2222-2222-222222222222','{"secreto":1}');
  insert into public.course_progress(user_id,course_id) values ('22222222-2222-2222-2222-222222222222','universo');
  perform set_config('request.jwt.claims','{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated"}',true);
  set local role authenticated;
  select count(*) into n from public.profiles; res := res || ' perfiles_visibles=' || n;
  select count(*) into n from public.user_state; res := res || ' estados_ajenos_visibles=' || n;
  select count(*) into n from public.course_progress; res := res || ' cursos_ajenos_visibles=' || n;
  insert into public.user_state(user_id,data) values ('11111111-1111-1111-1111-111111111111','{"favs":["a-pulpo"]}');
  select count(*) into n from public.user_state; res := res || ' ve_su_estado=' || n;
  update public.user_state set data='{}' where user_id='22222222-2222-2222-2222-222222222222'; get diagnostics n = row_count; res := res || ' update_ajeno=' || n;
  delete from public.user_state where user_id='22222222-2222-2222-2222-222222222222'; get diagnostics n = row_count; res := res || ' delete_ajeno=' || n;
  begin insert into public.user_state(user_id,data) values ('22222222-2222-2222-2222-222222222222','{}'); res := res || ' insert_ajeno=PERMITIDO';
  exception when others then res := res || ' insert_ajeno=bloqueado'; end;
  begin update public.profiles set role='admin' where id='11111111-1111-1111-1111-111111111111'; res := res || ' cambiar_rol=PERMITIDO';
  exception when others then res := res || ' cambiar_rol=bloqueado'; end;
  update public.profiles set display_name='Ana' where id='11111111-1111-1111-1111-111111111111'; get diagnostics n = row_count; res := res || ' cambiar_nombre=' || n;
  begin insert into public.user_state(user_id,data) values ('11111111-1111-1111-1111-111111111111','{}') on conflict (user_id) do update set data=excluded.data; get diagnostics n = row_count; res := res || ' upsert_propio=' || n;
  exception when others then res := res || ' upsert_propio=ERROR ' || sqlerrm; end;
  perform public.delete_my_account();
  reset role;
  select count(*) into n from auth.users where id='11111111-1111-1111-1111-111111111111'; res := res || ' cuenta_tras_borrar=' || n;
  select count(*) into n from public.user_state where user_id='11111111-1111-1111-1111-111111111111'; res := res || ' datos_tras_borrar=' || n;
  select count(*) into n from auth.users where id='22222222-2222-2222-2222-222222222222'; res := res || ' otra_cuenta_intacta=' || n;
  set local role anon;
  begin select count(*) into n from public.user_state; res := res || ' anon_ve=' || n; exception when others then res := res || ' anon=bloqueado'; end;
  raise exception 'RESULTADO:%', res;
end $$;
