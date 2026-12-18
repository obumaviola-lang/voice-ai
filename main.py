import json
import os
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, Request
from fastapi.responses import Response
from google import genai

load_dotenv()

app = FastAPI()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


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
    chat = client.chats.create(
        model="gemini-2.5-flash",
        config={"system_instruction": "You are a helpful phone assistant. Keep answers short and natural for speech."},
    )
    try:
        while True:
            raw = await ws.receive_text()
            data = json.loads(raw)

            if data.get("type") == "prompt":
                user_text = data.get("voicePrompt", "").strip()
                if not user_text:
                    continue

                response = chat.send_message(user_text)
                reply_text = response.text or "Sorry, I didn't catch that."

                await ws.send_text(
                    json.dumps({
                        "type": "text",
                        "token": reply_text,
                        "last": True,
                    })
                )
    except Exception:
        pass
