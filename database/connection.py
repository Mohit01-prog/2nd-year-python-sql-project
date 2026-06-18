

from sqlalchemy import create_engine, text, inspect

from sqlalchemy.orm import sessionmaker
from database.models import Base

# Using a local SQLite file to keep things fast and modular.
# (To upgrade to MySQL later, you just change this one string!)
DATABASE_URL = "sqlite:///weather_pipeline.db"

# Create the database engine
engine = create_engine(DATABASE_URL, echo=False)

# Create a session factory for our orchestrator to use later
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Generates the physical database file and creates our tables."""
    Base.metadata.create_all(bind=engine)
    
    # Check if 'humidity' column exists in 'weather_observations' table
    inspector = inspect(engine)
    if 'weather_observations' in inspector.get_table_names():
        columns = [col['name'] for col in inspector.get_columns('weather_observations')]
        if 'humidity' not in columns:
            print("Adding missing 'humidity' column to 'weather_observations' table...")
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE weather_observations ADD COLUMN humidity FLOAT;"))
            print("[OK] 'humidity' column successfully added!")
            
    print("[OK] Database initialized and tables created successfully!")