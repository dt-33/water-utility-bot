/**
 * db/init.js - Auto-run schema on first deploy
 *
 * Called once at server startup. Runs schema.sql to create the tables
 * if they don't exist yet. Safe to call on every restart — the
 * "already exists" error is caught and ignored.
 */

const pool = require('./index');
const fs   = require('fs');
const path = require('path');

async function initDb() {
  const schema = fs.readFileSync(path.join(__dirname, 'schema.sql'), 'utf8');
  try {
    await pool.query(schema);
    console.log('✅ Database schema initialised');
  } catch (err) {
    // Tables already exist on subsequent restarts — safe to ignore
    if (err.message.includes('already exists')) {
      console.log('ℹ️  Database tables already exist, skipping schema init');
    } else {
      throw err;
    }
  }
}

module.exports = initDb;
