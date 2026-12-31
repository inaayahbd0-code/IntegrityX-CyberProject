import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

url = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(url, pool_pre_ping=True)