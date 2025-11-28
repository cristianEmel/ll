from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models import Base

# Create engine
engine = create_engine(
    settings.database_url,
    connect_args={"connect_timeout": 1000},
    pool_timeout=60,  # Espera hasta 60s para obtener una conexión del pool
    pool_recycle=1800,  # Recicla conexiones viejas cada 30 min
    pool_pre_ping=True,  # Verifica que la conexión siga viva antes de usarla
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)
