# test_mercury.py
# PURPOSE: Test that our Mercury-2 API key works correctly
# This is NOT part of the final product — just a test script

import os
from openai import OpenAI
from dotenv import load_dotenv

# load_dotenv() reads the .env file and loads the keys into os.environ
# Without this, MERCURY_API_KEY would be empty
load_dotenv()

# Create an OpenAI client — but pointed at Mercury-2's URL
# Mercury-2 is fully OpenAI API compatible, so same library works!
# We just change: apiKey → our Mercury key, baseURL → Inception's URL
client = OpenAI(
    api_key=os.getenv("MERCURY_API_KEY"),       # reads from .env file
    base_url=os.getenv("MERCURY_BASE_URL")      # points to Mercury-2, not OpenAI
)

# Send a simple test message
print("🧠 Testing Mercury-2 connection...")

response = client.chat.completions.create(
    model=os.getenv("MERCURY_MODEL"),           # "mercury-2"
    messages=[
        {
            "role": "user",
            "content": "Say 'NEXUS AI is online' in one sentence."
        }
    ],
    max_tokens=50
)

# Print the AI's response
print("✅ Mercury-2 Response:", response.choices[0].message.content)
print("✅ Tokens used:", response.usage.total_tokens)