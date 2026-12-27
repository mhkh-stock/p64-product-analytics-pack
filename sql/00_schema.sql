-- P64 TaskNest SAMPLE schema (SQLite).
-- Timestamps stored UTC (ISO-8601 Z). event_date_pk is the
-- Asia/Karachi (UTC+05:00) calendar date, all day metrics use it.
DROP TABLE IF EXISTS quarantine_events;
DROP TABLE IF EXISTS clean_events;
DROP TABLE IF EXISTS raw_events;
DROP TABLE IF EXISTS users;
CREATE TABLE users (
  user_id TEXT PRIMARY KEY,
  signup_time_utc TEXT NOT NULL,
  signup_date_pk TEXT NOT NULL,
  acquisition_channel TEXT NOT NULL,
  country TEXT NOT NULL
);
CREATE TABLE raw_events (
  event_id TEXT NOT NULL,
  user_id TEXT,
  event_time_utc TEXT NOT NULL,
  ingested_at_utc TEXT NOT NULL,
  event_name TEXT NOT NULL,
  feature TEXT,
  platform TEXT
);
CREATE TABLE clean_events (
  event_id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(user_id),
  event_time_utc TEXT NOT NULL,
  ingested_at_utc TEXT NOT NULL,
  event_date_pk TEXT NOT NULL,
  event_name TEXT NOT NULL,
  feature TEXT,
  platform TEXT
);
CREATE TABLE quarantine_events (
  event_id TEXT NOT NULL,
  user_id TEXT,
  event_time_utc TEXT NOT NULL,
  event_name TEXT NOT NULL,
  feature TEXT,
  quarantine_reason TEXT NOT NULL
);
CREATE INDEX idx_clean_user_date ON clean_events(user_id, event_date_pk);
CREATE INDEX idx_clean_date_name ON clean_events(event_date_pk, event_name);
CREATE INDEX idx_clean_feature ON clean_events(feature);
