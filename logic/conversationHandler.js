const db = require('../db');
const { createCase, logEvent } = require('./caseLogger');
const flows = require('./flows');

async function handleMessage(message, case_id) {
  let topic;

  // If no case yet, detect topic and create one
  if (!case_id) {
    topic = detectTopic(message.toLowerCase());
    const newCase = await createCase(topic);
    case_id = newCase.id;
  } else {
    // Look up topic from existing case
    const caseResult = await db.query('SELECT topic FROM cases WHERE id = $1', [case_id]);
    topic = caseResult.rows[0]?.topic || 'general';
  }

  // Count how many steps have already happened
  const eventsResult = await db.query(
    'SELECT COUNT(*) FROM case_events WHERE case_id = $1',
    [case_id]
  );
  const stepIndex = parseInt(eventsResult.rows[0].count);

  // Log the customer's message as an event
  await logEvent(case_id, `step_${stepIndex}`, message);

  // Get the next bot reply from the flow
  const flow = flows[topic] || flows.general;
  const reply = flow[stepIndex] || "Your case is already being handled. Our team will be in touch soon. ✅";

  return { reply, case_id, topic, step: stepIndex + 1 };
}

function detectTopic(msg) {
  if (msg.includes('bill') || msg.includes('payment') || msg.includes('charge'))
    return 'billing';
  if (msg.includes('error') || msg.includes('bug') || msg.includes('broken') || msg.includes('issue'))
    return 'technical';
  if (msg.includes('return') || msg.includes('refund') || msg.includes('cancel'))
    return 'returns';
  return 'general';
}

module.exports = { handleMessage };
