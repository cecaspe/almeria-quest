-- Almería Quest: base de datos compartida del grupo (Supabase / PostgreSQL)
-- 1) CAMBIA la clave de la línea de abajo (mínimo 5 caracteres).
-- 2) Pega TODO este fichero en Supabase → SQL Editor → Run.
-- Se puede volver a ejecutar sin perder datos: solo actualiza la clave y las funciones.

create table if not exists public.aq_ajustes (id int primary key default 1 check (id = 1), clave text not null);

do $$
declare nueva text := 'CAMBIA-ESTA-CLAVE';
begin
  if nueva = 'CAMBIA-ESTA-CLAVE' or length(nueva) < 5 then
    raise exception 'Cambia la clave del grupo (mínimo 5 caracteres) antes de ejecutar';
  end if;
  insert into public.aq_ajustes values (1, encode(sha256(convert_to(nueva, 'UTF8')), 'hex'))
  on conflict (id) do update set clave = excluded.clave;
end $$;

create table if not exists public.aq_personas (
  id text primary key check (id ~ '^p[a-z0-9]{6,24}$'),
  secreto text not null,
  nombre text not null check (length(nombre) between 1 and 24),
  frase text not null default '' check (length(frase) <= 120),
  color text not null check (color ~ '^#[0-9a-f]{6}$'),
  img text not null check (length(img) <= 260000 and img ~ '^data:image/(webp|png);base64,'),
  v bigint not null,
  creado timestamptz not null default now()
);

create table if not exists public.aq_spots (
  id text primary key check (id ~ '^u[a-z0-9]{4,30}$'),
  autor text not null references public.aq_personas(id) on delete cascade,
  nombre text not null check (length(nombre) between 1 and 80),
  cat text not null check (length(cat) <= 20),
  sub text not null check (length(sub) <= 20),
  lat double precision not null check (lat between 35 and 39),
  lng double precision not null check (lng between -5 and 0),
  nota text not null default '' check (length(nota) <= 400),
  frase text not null default '' check (length(frase) <= 120),
  link text not null default '' check (length(link) <= 1000 and (link = '' or link like 'https://%')),
  creado timestamptz not null default now()
);

-- Nadie lee ni escribe las tablas directamente: solo a través de las funciones, que piden la clave.
alter table public.aq_ajustes enable row level security;
alter table public.aq_personas enable row level security;
alter table public.aq_spots enable row level security;
revoke all on public.aq_ajustes, public.aq_personas, public.aq_spots from public, anon, authenticated;

create or replace function public.aq_comprobar(p_clave text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select 1 from public.aq_ajustes a where a.clave = encode(sha256(convert_to(coalesce(p_clave, ''), 'UTF8')), 'hex')) then
    perform pg_sleep(0.6);
    raise exception 'clave incorrecta';
  end if;
end $$;

create or replace function public.aq_soy(p_id text, p_secreto text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select 1 from public.aq_personas p where p.id = p_id
      and p.secreto = encode(sha256(convert_to(coalesce(p_secreto, ''), 'UTF8')), 'hex')) then
    raise exception 'ese personaje no es tuyo';
  end if;
end $$;

create or replace function public.aq_leer(p_clave text) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public.aq_comprobar(p_clave);
  return jsonb_build_object(
    'personas', coalesce((select jsonb_agg(jsonb_build_object('id', p.id, 'name', p.nombre, 'phrase', p.frase, 'color', p.color, 'v', p.v) order by p.creado) from public.aq_personas p), '[]'::jsonb),
    'spots', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'host', s.autor, 'name', s.nombre, 'cat', s.cat, 'sub', s.sub, 'lat', s.lat, 'lng', s.lng, 'note', s.nota, 'say', s.frase, 'link', s.link) order by s.creado) from public.aq_spots s), '[]'::jsonb));
end $$;

create or replace function public.aq_caras(p_clave text, p_ids text[]) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public.aq_comprobar(p_clave);
  return coalesce((select jsonb_object_agg(p.id, p.img) from public.aq_personas p where p.id = any(p_ids)), '{}'::jsonb);
end $$;

create or replace function public.aq_guardar_persona(p_clave text, p_id text, p_secreto text, p_nombre text, p_frase text, p_color text, p_img text) returns bigint
language plpgsql security definer set search_path = '' as $$
declare ver bigint := (extract(epoch from clock_timestamp()) * 1000)::bigint;
begin
  perform public.aq_comprobar(p_clave);
  if length(coalesce(p_secreto, '')) < 20 then raise exception 'falta el secreto'; end if;
  if exists (select 1 from public.aq_personas p where p.id = p_id) then
    perform public.aq_soy(p_id, p_secreto);
    update public.aq_personas set nombre = p_nombre, frase = p_frase, color = p_color, img = p_img, v = ver where id = p_id;
  else
    if (select count(*) from public.aq_personas) >= 100 then raise exception 'el grupo está lleno'; end if;
    insert into public.aq_personas (id, secreto, nombre, frase, color, img, v)
    values (p_id, encode(sha256(convert_to(p_secreto, 'UTF8')), 'hex'), p_nombre, p_frase, p_color, p_img, ver);
  end if;
  return ver;
end $$;

create or replace function public.aq_borrar_persona(p_clave text, p_id text, p_secreto text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform public.aq_comprobar(p_clave);
  perform public.aq_soy(p_id, p_secreto);
  delete from public.aq_personas where id = p_id;
end $$;

create or replace function public.aq_guardar_spot(p_clave text, p_autor text, p_secreto text, p_spot jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare sid text := p_spot->>'id'; dueno text;
begin
  perform public.aq_comprobar(p_clave);
  perform public.aq_soy(p_autor, p_secreto);
  select s.autor into dueno from public.aq_spots s where s.id = sid;
  if dueno is not null and dueno <> p_autor then raise exception 'ese spot no es tuyo'; end if;
  if dueno is null and (select count(*) from public.aq_spots) >= 3000 then raise exception 'no caben más spots'; end if;
  insert into public.aq_spots (id, autor, nombre, cat, sub, lat, lng, nota, frase, link)
  values (sid, p_autor, p_spot->>'name', p_spot->>'cat', p_spot->>'sub', (p_spot->>'lat')::float8, (p_spot->>'lng')::float8,
    coalesce(p_spot->>'note', ''), coalesce(p_spot->>'say', ''), coalesce(p_spot->>'link', ''))
  on conflict (id) do update set nombre = excluded.nombre, cat = excluded.cat, sub = excluded.sub, lat = excluded.lat, lng = excluded.lng,
    nota = excluded.nota, frase = excluded.frase, link = excluded.link where public.aq_spots.autor = p_autor;
end $$;

create or replace function public.aq_borrar_spot(p_clave text, p_autor text, p_secreto text, p_id text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform public.aq_comprobar(p_clave);
  perform public.aq_soy(p_autor, p_secreto);
  delete from public.aq_spots where id = p_id and autor = p_autor;
end $$;

revoke execute on function public.aq_comprobar(text), public.aq_soy(text, text) from public, anon, authenticated;
revoke execute on function public.aq_leer(text), public.aq_caras(text, text[]), public.aq_guardar_persona(text, text, text, text, text, text, text),
  public.aq_borrar_persona(text, text, text), public.aq_guardar_spot(text, text, text, jsonb), public.aq_borrar_spot(text, text, text, text) from public;
grant execute on function public.aq_leer(text), public.aq_caras(text, text[]), public.aq_guardar_persona(text, text, text, text, text, text, text),
  public.aq_borrar_persona(text, text, text), public.aq_guardar_spot(text, text, text, jsonb), public.aq_borrar_spot(text, text, text, text) to anon, authenticated;

notify pgrst, 'reload schema';
