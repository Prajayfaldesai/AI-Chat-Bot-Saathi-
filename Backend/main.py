from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import openai
import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI()

# Allow React frontend to talk to FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load OpenAI API key
openai.api_key = os.getenv("OPENAI_API_KEY")

# Path to store chat history
HISTORY_FILE = "chat_history.json"

# Load chat history from file (or create default)
def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        # Start with a friendly system message
        default_history = [
            {
                "role": "system",
                "content": "You are 'Buddy', a friendly and supportive AI companion. Talk to the user in a warm, natural, and conversational way. Be encouraging, curious, and a good listener."
            }
        ]
        save_history(default_history)
        return default_history

def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

# Load chat history at startup
chat_history = load_history()

@app.get("/api/messages")
async def get_messages():
    # Return only user/assistant messages (skip system)
    messages = [msg for msg in chat_history if msg["role"] in ["user", "assistant"]]
    return {"messages": messages}

@app.post("/api/chat")
async def chat(request: Request):
    data = await request.json()
    user_message = data.get("message", "").strip()

    if not user_message:
        return {"error": "Message is empty"}

    # Add user message
    chat_history.append({"role": "user", "content": user_message})

    try:
        # Call OpenAI
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",  # or "gpt-4" if you have access
            messages=chat_history,
            max_tokens=300,
            temperature=0.8,
            top_p=1.0,
            frequency_penalty=0.5,
            presence_penalty=0.5,
        )
        ai_reply = response.choices[0].message["content"].strip()

        # Add AI reply
        chat_history.append({"role": "assistant", "content": ai_reply})

        # Save updated history
        save_history(chat_history)

        return {"response": ai_reply}
    except Exception as e:
        return {"error": f"OpenAI error: {str(e)}"}

@app.get("/", response_class=HTMLResponse)
async def serve_react():
    return HTMLResponse(content="<h1>Backend running. Frontend on port 3000.</h1>")
