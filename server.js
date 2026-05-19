require('dotenv').config();
const express = require('express');
const cors = require('cors');

const initDb = require('./db/init');          // ← auto-create tables on startup

const chatRoutes      = require('./routes/chat');
const casesRoutes     = require('./routes/cases');
const callbacksRoutes = require('./routes/callbacks');

const app = express();
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

app.use('/chat',      chatRoutes);
app.use('/cases',     casesRoutes);
app.use('/callbacks', callbacksRoutes);

const PORT = process.env.PORT || 3000;

// Initialise DB tables, then start listening
initDb()
  .then(() => {
    app.listen(PORT, () => {
      console.log(`Server running on port ${PORT}`);
    });
  })
  .catch((err) => {
    console.error('Failed to initialise database:', err);
    process.exit(1);
  });
