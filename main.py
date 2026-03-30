"""
main.py — FastAPI server that serves the static frontend and handles
chat requests by routing them to the ADK agent via Runner.
"""

import os
import uuid
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Import the root agent from our package
from stackoverflow_agent.agent import root_agent

app = FastAPI(title="StackOverflow Intelligence Agent")

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# ADK setup — use Runner (not InMemoryRunner) for full control
APP_NAME = "stackoverflow_agent"
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)


class ChatRequest(BaseModel):
    message: str
    session_id: str = ""


class ChatResponse(BaseModel):
    response: str
    session_id: str


@app.get("/")
async def serve_frontend():
    return FileResponse("static/index.html")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    sid = request.session_id or str(uuid.uuid4())

    # Ensure session exists
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id="web_user",
        session_id=sid,
    )

    if session is None:
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id="web_user",
            session_id=sid,
        )

    user_message = types.Content(
        role="user",
        parts=[types.Part(text=request.message)]
    )

    final_response = ""
    async for event in runner.run_async(
        user_id="web_user",
        session_id=session.id,
        new_message=user_message,
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text and event.author == root_agent.name:
                    final_response += part.text

    return ChatResponse(
        response=final_response or "I couldn't generate a response. Please try again.",
        session_id=session.id,
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
