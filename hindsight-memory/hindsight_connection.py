
import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

API_URL = os.getenv("HINDSIGHT_API_URL")
API_KEY = os.getenv("HINDSIGHT_API_KEY")
BANK_ID = os.getenv("HINDSIGHT_BANK_ID")

if not API_URL or not API_KEY or not BANK_ID:
    raise ValueError("Missing Hindsight configuration")

client = Hindsight(
    base_url=API_URL,
    api_key=API_KEY
)

print("Hindsight client initialized!")
print("Bank ID:", BANK_ID)
