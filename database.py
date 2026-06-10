from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Nama file database
SQLALCHEMY_DATABASE_URL = "sqlite:///./factory_monitor.db"

# Mesin penghubung ke database
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# Sesi komunikasi
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Kerangka dasar untuk tabel
Base = declarative_base()


# Fungsi pembuka dan penutup koneksi
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
