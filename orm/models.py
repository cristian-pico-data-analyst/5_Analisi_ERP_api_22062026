# models.py
from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey, Numeric
from database import Base

class ConfigVociSpesa(Base):
    __tablename__ = "Config_Voci_Spesa"
    CodiceVoce = Column(String(10), primary_key=True)
    DescrizioneVoce = Column(String(100), nullable=False)
    TipoVoce = Column(String(50), nullable=False)
    IsImponibileIRPEF = Column(Boolean, default=True)
    IsImponibileContributivo = Column(Boolean, default=True)

class Dipendente(Base):
    __tablename__ = "Dipendenti"
    ID_Dipendente = Column(Integer, primary_key=True, autoincrement=True)
    Cognome = Column(String(50), nullable=False)
    Nome = Column(String(50), nullable=False)
    CodiceFiscale = Column(String(16), unique=True, nullable=False)
    DataNascita = Column(Date, nullable=False)
    ComuneResidenza = Column(String(50), nullable=False)
    IBAN = Column(String(27), nullable=True)

class Contratto(Base):
    __tablename__ = "Contratti"
    ID_Contratto = Column(Integer, primary_key=True, autoincrement=True)
    ID_Dipendente = Column(Integer, ForeignKey("Dipendenti.ID_Dipendente", ondelete="CASCADE"), nullable=False)
    DataAssunzione = Column(Date, nullable=False)
    DataCessazione = Column(Date, nullable=True)
    InquadramentoLivello = Column(String(10), nullable=False)
    TipoCCNL = Column(String(50), nullable=False)
    PercentualePartTime = Column(Numeric(5, 2), default=100.00)

class VociRetributiveBase(Base):
    __tablename__ = "Voci_Retributive_Base"
    ID_Contratto = Column(Integer, ForeignKey("Contratti.ID_Contratto", ondelete="CASCADE"), primary_key=True)
    PagaBaseOrariaMensilizzata = Column(Numeric(10, 2), nullable=False)
    IndennitaContingenza = Column(Numeric(10, 2), default=0.00)
    SuperminimoAssorbibile = Column(Numeric(10, 2), default=0.00)

class Cedolino(Base):
    __tablename__ = "Cedolini"
    ID_Cedolino = Column(Integer, primary_key=True, autoincrement=True)
    ID_Contratto = Column(Integer, ForeignKey("Contratti.ID_Contratto"), nullable=False)
    NumeroFoglio = Column(String(20), unique=True, nullable=False)
    MeseCompetenza = Column(Date, nullable=False)
    LordoInBusta = Column(Numeric(10, 2), default=0.00)
    ContributiLavoratore = Column(Numeric(10, 2), default=0.00)
    TrattenutaIRPEF = Column(Numeric(10, 2), default=0.00)
    NettoDaPagare = Column(Numeric(10, 2), default=0.00)

class DettaglioCedolino(Base):
    __tablename__ = "Dettaglio_Cedolino"
    ID_Dettaglio = Column(Integer, primary_key=True, autoincrement=True)
    ID_Cedolino = Column(Integer, ForeignKey("Cedolini.ID_Cedolino", ondelete="CASCADE"), nullable=False)
    CodiceVoce = Column(String(10), ForeignKey("Config_Voci_Spesa.CodiceVoce"), nullable=False)
    QuantitaOreGiorni = Column(Numeric(6, 2), nullable=True)
    TariffaBase = Column(Numeric(10, 4), nullable=True)
    ImportoProgressivo = Column(Numeric(10, 2), nullable=False)

class RegistriMaturazione(Base):
    __tablename__ = "Registri_Maturazione_Ferie"
    ID_Cedolino = Column(Integer, ForeignKey("Cedolini.ID_Cedolino", ondelete="CASCADE"), primary_key=True)
    FerieMaturateMese = Column(Numeric(5, 2), nullable=False)
    FerieGoduteMese = Column(Numeric(5, 2), nullable=False)
    FerieResidueTotali = Column(Numeric(5, 2), nullable=False)
    TFR_MaturatoAnno = Column(Numeric(10, 2), nullable=False)