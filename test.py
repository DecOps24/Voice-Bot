# To run this code you need to install the following dependencies:
# pip install google-genai

import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()



def generate():
    # client = genai.Client(
    #     api_key=os.environ.get("GEMINI_API_KEY"),
    # )
    client = genai.Client(vertexai=True, project='voicebot-487208', location="global")

    model = "gemini-3-flash-preview"
    response = client.models.generate_content(
        model=model, contents="What's the largest planet in our solar system?"
    )

    print(response.text)

if __name__ == "__main__":
    generate()


