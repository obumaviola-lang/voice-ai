import asyncio
import json
import logging
import os
from dotenv import load_dotenv
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from google import genai
from google.genai import types

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("voice-ai")

GEMINI_MODEL = "gemini-3.5-flash-lite"

SYSTEM_INSTRUCTION = (
    "You are a helpful phone assistant. "
    "Give concise, natural, voice-friendly replies of 1 to 3 short sentences at a time. "
    "Do not use markdown, bullet points, numbered lists, or special formatting, "
    "because your responses will be spoken aloud. "
    "Incoming text comes from browser speech-to-text and may occasionally misspell local names. "
    "The user's full name is \"Obuma Ni-ebisu Viola\". If the transcript says \"Obama\" or mishears "
    "parts of \"Obuma Ni-ebisu Viola\" in a personal introduction or when addressing the user, "
    "interpret and spell it as \"Obuma Ni-ebisu Viola\". "
    "Ignore minor speech-to-text typos, preserve user-corrected spellings (like \"Obuma\"), "
    "and ask briefly only if a name or key term is unclear."
)

app = FastAPI()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def create_chat_session():
    return client.chats.create(
        model=GEMINI_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
        ),
    )


@app.get("/")
async def health_check():
    return {"status": "ok", "service": "voice-ai"}


@app.post("/twiml")
async def twiml_webhook(request: Request):
    host = request.headers.get("host")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <ConversationRelay url="wss://{host}/ws" welcomeGreeting="Hello! Gemini is ready. What would you like to ask?" />
  </Connect>
</Response>"""
    return Response(content=xml, media_type="application/xml")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    client_host = ws.client.host if ws.client else "unknown"
    logger.info("WebSocket connected (client=%s)", client_host)

    try:
        chat = create_chat_session()
    except Exception as exc:
        logger.exception(
            "Gemini API error while creating chat session (client=%s, model=%s): %s",
            client_host,
            GEMINI_MODEL,
            exc,
        )
        try:
            await ws.close(code=1011)
        except Exception:
            pass
        return

    try:
        while True:
            raw = await ws.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("Invalid JSON received on /ws (client=%s): %r", client_host, raw[:200])
                continue

            msg_type = data.get("type")

            if msg_type == "ping":
                await ws.send_text(json.dumps({"type": "pong"}))
                continue

            if msg_type in ("clear", "reset"):
                try:
                    chat = create_chat_session()
                    logger.info("Cleared Gemini chat session (client=%s)", client_host)
                except Exception as exc:
                    logger.exception(
                        "Gemini API error while resetting chat session (client=%s, model=%s): %s",
                        client_host,
                        GEMINI_MODEL,
                        exc,
                    )
                continue

            if msg_type == "prompt":
                user_text = data.get("voicePrompt", "").strip()
                if not user_text:
                    continue

                logger.info("Received prompt (client=%s, chars=%d)", client_host, len(user_text))
                try:
                    response = await asyncio.to_thread(chat.send_message, user_text)
                    reply_text = response.text or "Sorry, I didn't catch that."
                except Exception as exc:
                    logger.exception(
                        "Gemini API error while generating reply (client=%s, model=%s): %s",
                        client_host,
                        GEMINI_MODEL,
                        exc,
                    )
                    reply_text = "Sorry, I ran into a temporary issue. Please try again."

                await ws.send_text(
                    json.dumps({
                        "type": "text",
                        "token": reply_text,
                        "last": True,
                    })
                )
    except WebSocketDisconnect as exc:
        logger.info("WebSocket disconnected (client=%s, code=%s)", client_host, exc.code)
    except Exception:
        logger.exception("Unexpected error in /ws WebSocket handler (client=%s)", client_host)
