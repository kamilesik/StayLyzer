-- Wygenerowane z portier/schema.py (python -m portier schema). Nie edytuj ręcznie.

CREATE TABLE IF NOT EXISTS rate_obs (
  client_id text,
  origin text,
  observed_at timestamp,
  hotel_key text,
  check_in date,
  nights integer,
  adults integer,
  rooms integer,
  status text,
  price_eur double precision,
  n_offers integer,
  offers text,
  fx_eur_pln double precision,
  err text,
  ref text
);

CREATE TABLE IF NOT EXISTS properties (
  client_id text,
  hotel_key text,
  name text,
  role text,
  distance_km double precision,
  capacity_units integer,
  rating double precision,
  n_reviews integer,
  kind text,
  source text
);

CREATE TABLE IF NOT EXISTS weather (
  client_id text,
  origin text,
  observed_at timestamp,
  forecast_date date,
  lead_days integer,
  temp_max_c double precision,
  temp_min_c double precision,
  precip_mm double precision,
  wind_max_kmh double precision,
  wmo_code integer,
  description text
);

CREATE TABLE IF NOT EXISTS demand_class (
  client_id text,
  origin text,
  observed_at timestamp,
  hotel_key text,
  method text,
  day date,
  label text,
  price_eur double precision
);

CREATE INDEX IF NOT EXISTS rate_obs_lookup ON rate_obs (client_id, hotel_key, check_in, nights, observed_at);
