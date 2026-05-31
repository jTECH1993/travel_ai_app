import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

# RapidAPI Hosts
RAPIDAPI_HOST_WEATHER = os.getenv("RAPIDAPI_HOST_WEATHER")
RAPIDAPI_HOST_CURRENCY = os.getenv("RAPIDAPI_HOST_CURRENCY")
RAPIDAPI_HOST_PLACES = os.getenv("RAPIDAPI_HOST_PLACES")

# LangSmith variables are automatically loaded into os.environ by dotenv
# and picked up by LangChain/LangSmith automatically.


# Paths
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "trips.db")
RAG_DATA_PATH = os.path.join(BASE_DIR, "rag_data", "travel_safety_guide.txt")
