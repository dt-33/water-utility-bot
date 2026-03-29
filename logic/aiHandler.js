const Groq = require('groq-sdk');

const groq = new Groq({ apiKey: process.env.GROQ_API_KEY });

async function getAIReply(topic, history) {
  const systemPrompt = `You are a friendly and professional customer service assistant.
The customer is contacting you about a "${topic}" issue.
Ask one focused follow-up question at a time. After 2-3 exchanges, provide a resolution.
Be concise and warm. Keep responses under 2-3 sentences.`;

  const messages = [
    { role: 'system', content: systemPrompt },
    ...history.map(msg => ({
      role: msg.role === 'assistant' ? 'assistant' : 'user',
      content: msg.content
    }))
  ];

  const response = await groq.chat.completions.create({
    model: 'llama-3.1-8b-instant',
    messages: messages,
    max_tokens: 256
  });

  return response.choices[0].message.content;
}

module.exports = { getAIReply };
