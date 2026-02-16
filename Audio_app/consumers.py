import asyncio
import wave
import os
import time
import PyPDF2
import pathlib
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from google import genai
from google.genai import types
from dotenv import load_dotenv
import traceback

load_dotenv()

# Use the correct Model ID. 
# Options: "gemini-2.0-flash-exp", "gemini-1.5-flash-latest"
MODEL_ID = "models/gemini-2.5-flash-native-audio-latest"

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(api_version='v1alpha')
)

file_path = pathlib. Path("/mnt/d/Codes/VoiceBot/Voice-Bot/Health Companion – Health.pdf")
pdf_text = ""
with open(file_path, "rb") as f:
    reader = PyPDF2.PdfReader(f)
    for page in reader.pages:
        pdf_text += page.extract_text()

class AudioConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        print("✅ Client connected. Session initializing...")
        self.audio_in_queue = asyncio.Queue()
        self.gemini_task = asyncio.create_task(self.run_gemini_session())

    async def disconnect(self, close_code):
        if hasattr(self, 'gemini_task'):
            self.gemini_task.cancel()
        print("❌ Client disconnected.")

    async def receive(self, text_data=None, bytes_data=None):
        if bytes_data:
            # Pass audio to Gemini queue
            await self.audio_in_queue.put(bytes_data)

        elif text_data:
        # Catch JSON signals from the frontend
            try:
                data = json.loads(text_data)
                if data.get("type") == "end_of_turn":
                    await self.audio_in_queue.put("END_OF_TURN")
            except json.JSONDecodeError:
                pass

    async def run_gemini_session(self):
        try:
            # 1. Prepare Context (Keep it short for latency)
            # Hardcoded text for testing to ensure PDF errors don't break flow

            
            config = {
                            "system_instruction": (
                                f"You are a policy assistant. Here is the policy document content:\n\n"
                                f"{pdf_text}\n\n"
                                "Use ONLY the information above to answer questions. Speak in English."
                            ),
                            "response_modalities": ["AUDIO"],
                        }

            print(f"🚀 Connecting to Gemini Live ({MODEL_ID})...")
            async with client.aio.live.connect(model=MODEL_ID, config=config) as session:
                print("🔗 Connected to Gemini.")

                # 3. Simple greeting to start the audio engine
                await session.send(input=types.LiveClientContent(
                    turns=[types.Content(role="user", parts=[types.Part(text="Hello, I'm ready to ask about the policy.")])],
                    turn_complete=True
                ))

                # 3. Create concurrent tasks: Sender (Mic) & Receiver (Speaker)
                # We use asyncio.gather to run both sending and receiving loop simultaneously
                sender_task = asyncio.create_task(self.send_mic_audio(session))
                receiver_task = asyncio.create_task(self.receive_gemini_audio(session))

                # Wait for either to finish (usually connection close)
                done, pending = await asyncio.wait(
                    [sender_task, receiver_task],
                    return_when=asyncio.FIRST_COMPLETED
                )

                for task in pending:
                    task.cancel()

        except Exception as e:
            print(f"❌ Gemini Session Error: {e}")
            traceback.print_exc()


    async def send_mic_audio(self, session):
        try:
            while True:
                chunk = await self.audio_in_queue.get()
                
                # If we are using Gemini's internal VAD, we don't need to send manual signals.
                # Just send the audio bytes as they come.
                if isinstance(chunk, bytes) and len(chunk) > 0:
                    await session.send(
                        input=types.LiveClientRealtimeInput(
                            media_chunks=[
                                types.Blob(
                                    data=chunk, 
                                    mime_type="audio/pcm;rate=16000"
                                )
                            ]
                        )
                    )
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error in send_mic_audio: {e}")


    async def receive_gemini_audio(self, session):
        """Continually reads from Gemini and pushes to websocket"""
        try:
            while True:
                async for response in session.receive():
                    if response.server_content and response.server_content.model_turn:
                        for part in response.server_content.model_turn.parts:
                            if part.inline_data:
                                # Send audio back to browser
                                await self.send(bytes_data=part.inline_data.data)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error receiving from Gemini: {e}")