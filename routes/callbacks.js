const express = require('express');
const router = express.Router();
const db = require('../db');

router.post('/', async (req, res) => {
  const { case_id, due_at, notes } = req.body;
  try {
    const result = await db.query(
      'INSERT INTO callbacks (case_id, due_at, notes) VALUES ($1, $2, $3) RETURNING *',
      [case_id, due_at, notes]
    );
    res.status(201).json(result.rows[0]);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Failed to create callback' });
  }
});

router.get('/', async (req, res) => {
  try {
    const result = await db.query(
      "SELECT * FROM callbacks WHERE status = 'pending' ORDER BY due_at ASC"
    );
    res.json(result.rows);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Failed to fetch callbacks' });
  }
});

// Mark a callback as done
router.patch('/:id', async (req, res) => {
  const { id } = req.params;
  const { status } = req.body;
  try {
    const result = await db.query(
      'UPDATE callbacks SET status = $1 WHERE id = $2 RETURNING *',
      [status, id]
    );
    res.json(result.rows[0]);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Failed to update callback' });
  }
});


module.exports = router;
