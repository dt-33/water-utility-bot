require('dotenv').config();
const express = require('express');
const cors = require('cors');

const chatRoutes = require('./routes/chat');
const casesRoutes = require('./routes/cases');
const callbacksRoutes = require('./routes/callbacks');

const app = express();
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

app.use('/chat', chatRoutes);
app.use('/cases', casesRoutes);
app.use('/callbacks', callbacksRoutes);

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
