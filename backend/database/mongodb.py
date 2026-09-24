from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME")

client = AsyncIOMotorClient(MONGO_URL)

db = client[DATABASE_NAME]

# Synchronous client for writes from worker threads (AI calls run via
# asyncio.to_thread, where the async motor client cannot be used).
sync_client = MongoClient(MONGO_URL)

sync_db = sync_client[DATABASE_NAME]