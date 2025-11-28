# QuickMart Voice Ordering Assistant

A voice-powered grocery and food ordering assistant that lets you shop hands-free. Just talk to it like you'd talk to a friend at the store.

## What This Does

Ever wished you could order groceries while cooking, driving, or just relaxing on your couch? This project makes that happen. You speak, the assistant listens, adds items to your cart, and places your order — all through natural conversation.

**Try saying things like:**
- "Add 2 bottles of milk to my cart"
- "I need ingredients for a peanut butter sandwich"
- "What's in my cart?"
- "Remove the bread"
- "Place my order"

The assistant understands context. Ask for "ingredients for pasta" and it'll add pasta, sauce, and cheese automatically. Want to know your total? Just ask.

## The Tech Behind It

This isn't your typical click-through shopping app. Here's what powers the voice experience:

| Component | What It Does |
|-----------|--------------|
| **Deepgram Nova-3** | Converts your voice to text (really fast) |
| **Google Gemini 2.5 Flash** | Understands what you mean and decides what to do |
| **Murf Falcon TTS** | Speaks back to you in a natural voice |
| **LiveKit** | Handles the real-time audio streaming |

## Getting Started

### You'll Need

- Python 3.9 or higher
- Node.js 18 or higher with pnpm
- A microphone (obviously)
- API keys for Deepgram, Google AI, and Murf

### Setup

**1. Clone and enter the project:**
```bash
git clone <your-repo-url>
cd quickmart-voice-assistant
```

**2. Set up the backend:**
```bash
cd backend
pip install -r requirements.txt
```

Create a `.env.local` file in the backend folder:
```
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
LIVEKIT_URL=ws://localhost:7880

DEEPGRAM_API_KEY=your_key_here
MURF_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here
```

**3. Set up the frontend:**
```bash
cd frontend
pnpm install
```

Create a `.env.local` file in the frontend folder:
```
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
LIVEKIT_URL=ws://localhost:7880
```

### Running It

You'll need three terminals open:

**Terminal 1 — Start LiveKit server:**
```bash
./livekit-server --dev
```

**Terminal 2 — Start the voice agent:**
```bash
cd backend
python src/agent.py dev
```

**Terminal 3 — Start the web app:**
```bash
cd frontend
pnpm dev
```

Now open http://localhost:3000, click "Start call", and start talking.

## Project Structure

```
├── backend/
│   ├── src/agent.py      # The voice agent logic
│   ├── order_agent.py    # Cart and order management
│   ├── catalog.json      # Available products
│   └── orders/           # Saved orders go here
├── frontend/             # The web interface
└── livekit-server.exe    # Local LiveKit server
```

## How Orders Work

When you place an order, it gets saved as a JSON file in `backend/orders/`. Each order includes:
- Order ID and timestamp
- Customer name and address
- Items with quantities and prices
- Total amount

## Available Products

The catalog includes everyday items across three categories:

**Groceries:** Bread, eggs, milk, pasta, cheese, fruits, vegetables  
**Snacks:** Potato chips, yogurt  
**Prepared Foods:** Sandwiches, pizza

**Recipe Bundles:**
- "Peanut butter sandwich" → Bread + Peanut Butter + Jelly
- "Pasta for two" → Spaghetti + Sauce + Cheese
- "Fruit snack" → Apples + Bananas

## Built With

This project was created as part of the Murf AI Voice Agent Challenge, showcasing what's possible when you combine fast speech recognition, smart language models, and natural text-to-speech in a real-world application.

## License

MIT License — do whatever you want with it.

---

*Built during the 10 Days of AI Voice Agents Challenge by Murf AI*
