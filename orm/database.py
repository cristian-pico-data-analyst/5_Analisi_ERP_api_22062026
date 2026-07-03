# database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Configurazione SQLAlchemy
DATABASE_URL = "mssql+pyodbc://@CRIS\\SQLEXPRESS/ERP_Payroll_System?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes"

# Creazione del motore di connessione
engine = create_engine(DATABASE_URL, echo=False)

# Creazione della "Fabbrica di Sessioni"
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base da cui erediteranno tutti i nostri modelli (le tabelle)
Base = declarative_base()

# Generatore di dipendenze: apre e chiude la porta col DB in modo sicuro
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()