/**
 * WhatsApp Web.js Bridge for SecondBrain
 * Maintains WhatsApp Web session and forwards messages to Python API
 */

const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const express = require('express');
const cors = require('cors');
require('dotenv').config();

// Configuration
const PYTHON_API_URL = process.env.PYTHON_API_URL || 'http://localhost:8000';
const BRIDGE_PORT = process.env.NODE_BRIDGE_PORT || 3001;
const BRIDGE_API_TOKEN = process.env.BRIDGE_API_TOKEN;
const ALLOWED_WHATSAPP_NUMBER = process.env.ALLOWED_WHATSAPP_NUMBER;

// Express app
const app = express();
app.use(cors());
app.use(express.json());

// WhatsApp client
const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: {
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox'],
  },
});

// Track client status
let clientReady = false;

// QR Code event
client.on('qr', (qr) => {
  console.log('QR Code received. Scan with your phone:');
  qrcode.generate(qr, { small: true });
});

// Ready event
client.on('ready', () => {
  console.log('✅ WhatsApp client is ready!');
  clientReady = true;
});

// Message event
client.on('message', async (message) => {
  try {
    console.log(`📨 Message from ${message.from}: ${message.body}`);

    // Skip group messages and media
    if (message.isGroupMsg || message.hasMedia) {
      return;
    }

    // Extract phone number (remove @c.us suffix)
    const fromNumber = message.from.replace('@c.us', '');

    // Only process messages from specific number if configured
    if (ALLOWED_WHATSAPP_NUMBER && fromNumber !== ALLOWED_WHATSAPP_NUMBER) {
      console.log(`⏭️ Skipping message from ${fromNumber} (not from allowed number)`);
      return;
    }

    // Forward to Python API
    const response = await fetch(`${PYTHON_API_URL}/webhook/whatsapp`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from_number: fromNumber,
        message: message.body,
        timestamp: new Date().toISOString(),
      }),
    });

    if (!response.ok) {
      console.error(`❌ Python API error: ${response.status}`);
    } else {
      console.log('✅ Message forwarded to Python API');
    }
  } catch (error) {
    console.error('❌ Error processing message:', error);
  }
});

// Simple token auth for sensitive endpoints
const requireAuth = (req, res, next) => {
  if (!BRIDGE_API_TOKEN) {
    return res.status(500).json({ error: 'Bridge API token not configured' });
  }

  const token = req.header('x-bridge-token');
  if (token !== BRIDGE_API_TOKEN) {
    return res.status(401).json({ error: 'Unauthorized' });
  }

  next();
};

// Disconnected event
client.on('disconnected', (reason) => {
  console.log('⚠️ Client disconnected:', reason);
  clientReady = false;
});

// Express endpoints

// Health check
app.get('/status', (req, res) => {
  res.json({
    status: clientReady ? 'ready' : 'initializing',
    connected: clientReady,
  });
});

// Send message endpoint
app.post('/send', requireAuth, async (req, res) => {
  try {
    const { to, message } = req.body;

    if (!to || !message) {
      return res.status(400).json({ error: 'Missing "to" or "message"' });
    }

    if (!clientReady) {
      return res.status(503).json({ error: 'WhatsApp client not ready' });
    }

    // Format phone number for WhatsApp
    const chatId = `${to}@c.us`;

    try {
      // Get chat first, then send message (more reliable)
      const chat = await client.getChatById(chatId);
      await chat.sendMessage(message);
      console.log(`✉️ Message sent to ${to}`);
      res.json({ success: true, message: 'Message sent' });
    } catch (sendError) {
      // Known issue with whatsapp-web.js: markedUnread property error
      // Message is still processed in Notion, just no WhatsApp confirmation
      console.error(`⚠️ Send error details:`, sendError);
      const errorMsg = sendError?.message || sendError?.toString() || '';
      if (errorMsg.includes('markedUnread')) {
        console.log(`⚠️ Message processed but WhatsApp confirmation failed (known whatsapp-web.js issue)`);
        res.json({ success: true, message: 'Message processed (no WhatsApp confirmation due to library issue)' });
      } else {
        throw sendError;
      }
    }
  } catch (error) {
    console.error('❌ Error sending message:', error);
    const errorMessage = error?.message || error?.toString() || 'Unknown error sending message';
    res.status(500).json({ error: errorMessage });
  }
});

// Get info endpoint
app.get('/info', requireAuth, async (req, res) => {
  try {
    if (!clientReady) {
      return res.status(503).json({ error: 'Client not ready' });
    }

    const info = await client.getWWebVersion();
    res.json({
      status: 'ready',
      whatsappVersion: info,
      clientReady: clientReady,
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Root endpoint
app.get('/', (req, res) => {
  res.json({
    name: 'SecondBrain WhatsApp Bridge',
    version: '1.0.0',
    status: clientReady ? 'ready' : 'initializing',
    endpoints: {
      status: '/status',
      send: '/send (POST)',
      info: '/info',
    },
  });
});

// Start server
app.listen(BRIDGE_PORT, () => {
  console.log(`🚀 WhatsApp Bridge running on port ${BRIDGE_PORT}`);
});

// Initialize WhatsApp client
client.initialize();

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\n⏹️ Shutting down...');
  client.destroy();
  process.exit(0);
});
