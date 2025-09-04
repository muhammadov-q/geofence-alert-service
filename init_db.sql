CREATE TABLE IF NOT EXISTS geofences (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  center_lat DOUBLE PRECISION NOT NULL,
  center_lon DOUBLE PRECISION NOT NULL,
  radius_km DOUBLE PRECISION NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

CREATE TABLE IF NOT EXISTS device_states (
  device_id TEXT PRIMARY KEY,
  last_state TEXT NOT NULL, -- 'in' or 'out'
  last_lat DOUBLE PRECISION,
  last_lon DOUBLE PRECISION,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

--Not required for basic functionality but useful for tracking history of all exit/enter events
CREATE TABLE IF NOT EXISTS geo_events (
  id SERIAL PRIMARY KEY,
  device_id TEXT NOT NULL,
  event_type TEXT NOT NULL, -- 'exit' or 'enter'
  lat DOUBLE PRECISION NOT NULL,
  lon DOUBLE PRECISION NOT NULL,
  event_time TIMESTAMP WITH TIME ZONE DEFAULT now(),
  payload JSONB
);
