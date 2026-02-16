from google import genai
import os

# Replace with your actual key if not in environment
client = genai.Client(api_key="AIzaSyB8Jw8nWMOur4w_Jp67Ow03nGMW7bTLuNM")

print("Checking models for Live API support...")
for m in client.models.list():
    # We are looking for models that support 'bidiGenerateContent'
    if 'bidiGenerateContent' in m.supported_actions:
        print(f"✅ SUPPORTED: {m.name}")