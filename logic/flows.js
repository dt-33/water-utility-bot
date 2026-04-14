const flows = {
  billing: [
    "I can help with a billing issue. Can you share the email address on your account?",
    "Thanks! What charge are you disputing? Please share the amount and date.",
    "Got it — your billing case has been logged. Our team will follow up within 24 hours. ✅"
  ],
  technical: [
    "Sorry to hear you're having a technical issue. Can you describe the error or problem you're seeing?",
    "Thanks. What device and browser are you using?",
    "Got it — your technical case has been filed. We'll be in touch shortly. ✅"
  ],
  returns: [
    "I can help with a return. Do you have your order number handy?",
    "Thanks! What is the reason for the return?",
    "Return request logged! You'll receive a return label via email within 2 hours. ✅"
  ],
  general: [
    "Thanks for reaching out! Could you tell me more about what you need help with?",
    "Thanks for the details. I've passed this to our support team — they'll be in touch soon. ✅"
  ]
};

module.exports = flows;
