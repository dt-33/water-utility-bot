const db = require('../db');

async function createCase(topic = 'general') {
  const result = await db.query(
    'INSERT INTO cases (topic) VALUES ($1) RETURNING *',
    [topic]
  );
  return result.rows[0];
}

async function logEvent(case_id, step, answer) {
  const result = await db.query(
    'INSERT INTO case_events (case_id, step, answer) VALUES ($1, $2, $3) RETURNING *',
    [case_id, step, answer]
  );
  return result.rows[0];
}

module.exports = { createCase, logEvent };
