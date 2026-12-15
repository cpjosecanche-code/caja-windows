-- Paso 73 (15 dic 2026): app de Android "Panel Modelorama".
-- El celular con la app se guarda en la MISMA tabla suscripciones_push, con endpoint 'fcm:<token>'.
-- Así pedir_autorizacion, solicitudes_pendientes, push_probar y push_quitar siguen igual, sin tocarlas.
-- Va junto con la función "avisos" versión 3 (supabase/functions/avisos/index.ts).
create or replace function public.push_registrar_app(p_token text, p_dispositivo text default null)
returns jsonb language plpgsql security definer set search_path to 'public' as $$
declare yo empleados := mi_empleado();
begin
  if yo.rol is distinct from 'dueno' then return jsonb_build_object('ok', false, 'motivo', 'solo_dueno'); end if;
  if coalesce(p_token, '') !~ '^[A-Za-z0-9_:.-]+$' or length(p_token) not between 50 and 4000 then
    return jsonb_build_object('ok', false, 'motivo', 'suscripcion_no_valida');
  end if;
  insert into suscripciones_push (endpoint, empleado_id, p256dh, auth, dispositivo)
  values ('fcm:' || p_token, yo.id, '', '', left('App Panel Modelorama · ' || coalesce(p_dispositivo, ''), 200))
  on conflict (endpoint) do update set empleado_id = excluded.empleado_id, dispositivo = excluded.dispositivo,
    ultimo_error = null;
  return jsonb_build_object('ok', true);
end $$;
revoke all on function public.push_registrar_app(text, text) from public, anon;
grant execute on function public.push_registrar_app(text, text) to authenticated;
