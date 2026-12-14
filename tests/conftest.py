import os

# app.config reads the key at import time; the tests never call OpenAI.
os.environ.setdefault("OPENAI_API_KEY", "test-key")
