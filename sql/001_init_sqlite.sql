-- SQLite schema for MVP

create table if not exists users (
  tg_user_id integer primary key,
  tg_chat_id integer,
  created_at text not null default (datetime('now'))
);

create table if not exists user_settings (
  tg_user_id integer primary key references users(tg_user_id) on delete cascade,
  birthday text,
  zodiac_sign text,
  view_mode text not null default 'all',
  tz_offset_min integer not null default 180,
  push_hour_local integer not null default 9,
  push_enabled integer not null default 1,
  last_push_date text,
  horoscope_style text not null default 'absurd',
  regen_date_utc text,
  regen_used integer not null default 0,
  menu_message_id integer,
  last_horoscope_message_id integer,
  last_horoscope_date text,
  created_at text not null default (datetime('now')),
  updated_at text not null default (datetime('now'))
);

create table if not exists entitlements (
  id integer primary key autoincrement,
  tg_user_id integer not null references users(tg_user_id) on delete cascade,
  kind text not null,
  expires_at text not null,
  created_at text not null default (datetime('now'))
);

create index if not exists entitlements_user_idx on entitlements(tg_user_id, kind, expires_at);

create table if not exists content_items (
  id integer primary key autoincrement,
  target_date text not null,
  zodiac_sign text not null,
  tone text not null,
  text text not null,
  created_at text not null default (datetime('now')),
  unique (target_date, zodiac_sign, tone)
);

-- Premium: per-user regenerated content (does not overwrite global daily texts)
create table if not exists user_content_items (
  id integer primary key autoincrement,
  tg_user_id integer not null references users(tg_user_id) on delete cascade,
  target_date text not null,
  tone text not null,
  text text not null,
  created_at text not null default (datetime('now')),
  unique (tg_user_id, target_date, tone)
);

-- History of delivered horoscope messages per user/day (for Archive restore)
create table if not exists user_history (
  tg_user_id integer not null references users(tg_user_id) on delete cascade,
  target_date text not null,
  message_text text not null,
  created_at text not null default (datetime('now')),
  primary key (tg_user_id, target_date)
);

