# voice-ai

Real-time voice AI assistant powered by a Lovable frontend, a FastAPI WebSocket backend on Railway, and Google Gemini.

## Links

- **Live App (Lovable Frontend):** https://voice-bloom-conversation.lovable.app
- **Backend API (Railway):** https://voice-ai-production-7b5181a2.up.railway.app
- **GitHub Repository:** https://github.com/obumaviola-lang/voice-ai

## Architecture

1. **Lovable Frontend:** Captures browser speech-to-text or quick starter prompts, sends prompts over `wss://voice-ai-production-7b5181a2.up.railway.app/ws`, and speaks replies aloud.
2. **FastAPI WebSocket Backend:** Runs on Railway, serving `GET /` health checks, `POST /twiml` Twilio ConversationRelay webhooks, and stateful `/ws` WebSocket chat sessions.
3. **Google Gemini (`gemini-3.5-flash-lite`):** Generates concise, voice-friendly 1–3 sentence replies via `google-genai` multi-turn chat sessions.

## Test Status

- `GET /` health check: **Passing** (`200 OK`, `{"status": "ok", "service": "voice-ai"}`)
- `POST /twiml` Twilio ConversationRelay endpoint: **Passing** (`200 OK`, valid TwiML pointing to `wss://voice-ai-production-7b5181a2.up.railway.app/ws`)
- `WSS /ws` frontend-to-Gemini WebSocket flow: **Passing** (connected and replying live)
- Inbound Twilio phone call test: **Pending** Twilio Console webhook configuration
