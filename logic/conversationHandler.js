const db = require('../db');
const { createCase, logEvent } = require('./caseLogger');
const { getAIReply } = require('./aiHandler');

async function handleMessage(message, case_id) {
  let topic;

  if (!case_id) {
    topic = detectTopic(message.toLowerCase());
    const newCase = await createCase(topic);
    case_id = newCase.id;
  } else {
    const result = await db.query('SELECT topic FROM cases WHERE id = $1', [case_id]);
    topic = result.rows[0]?.topic || 'general';
  }

  // Fetch full conversation history from DB
  const eventsResult = await db.query(
    'SELECT step, answer FROM case_events WHERE case_id = $1 ORDER BY timestamp ASC',
    [case_id]
  );

  // Build history for Gemini
  const history = eventsResult.rows.map(e => ({
    role: e.step === 'bot' ? 'assistant' : 'user',
    content: e.answer
  }));

  history.push({ role: 'user', content: message });

  // Log customer message
  await logEvent(case_id, 'user', message);

  // Get AI reply
  const reply = await getAIReply(topic, history);

  // Log bot reply
  await logEvent(case_id, 'bot', reply);

  return { reply, case_id, topic };
}

function detectTopic(msg) {
  if (msg.includes('bill') || msg.includes('payment') || msg.includes('charge')) return 'billing';
  if (msg.includes('error') || msg.includes('bug') || msg.includes('broken') || msg.includes('issue')) return 'technical';
  if (msg.includes('return') || msg.includes('refund') || msg.includes('cancel')) return 'returns';
  return 'general';
}

module.exports = { handleMessage };
