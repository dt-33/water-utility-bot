const express = require('express');
const router = express.Router();
const { handleMessage } = require('../logic/conversationHandler');

router.post('/', async (req, res) => {
  const { message, case_id } = req.body;
  if (!message) return res.status(400).json({ error: 'Message is required' });

  try {
    const result = await handleMessage(message, case_id);
    res.json(result);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

module.exports = router;
