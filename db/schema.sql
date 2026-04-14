CREATE TABLE cases (
  id SERIAL PRIMARY KEY,
  topic TEXT,
  status TEXT DEFAULT 'open',
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE case_events (
  id SERIAL PRIMARY KEY,
  case_id INTEGER REFERENCES cases(id),
  step TEXT,
  answer TEXT,
  timestamp TIMESTAMP DEFAULT NOW()
);

CREATE TABLE callbacks (
  id SERIAL PRIMARY KEY,
  case_id INTEGER REFERENCES cases(id),
  due_at TIMESTAMP,
  status TEXT DEFAULT 'pending',
  notes TEXT
);
