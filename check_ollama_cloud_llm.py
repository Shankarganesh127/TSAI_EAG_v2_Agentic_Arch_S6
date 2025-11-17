from openai import OpenAI
import os
import dotenv

# Load environment variables from .env file
dotenv.load_dotenv()


SERVER_URL = os.getenv("LOCAL_HOST","http://10.0.4.205:8080/")  # Replace with your server URL
API_KEY = os.getenv("LOCAL_OLLAMA_API_KEY")
MODEL = "gpt-oss:20b"  # Replace with your desired model

# Point to your Open WebUI instance
client = OpenAI(
    base_url=f"{SERVER_URL}api",
    api_key=API_KEY,
)

# Ask a simple question
response = client.chat.completions.create(
    model=MODEL,  # or any model shown in your WebUI
    messages=[{"role": "user", "content": "What is geometry?"}],
)

print(response.choices[0].message.content)
