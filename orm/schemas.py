# schemas.py
import datetime
from typing import Optional
from pydantic import BaseModel

class ConfigVociSpesa_Schema(BaseModel):
    CodiceVoce: str
    DescrizioneVoce: str
    TipoVoce: str
    IsImponibileIRPEF: bool = True
    IsImponibileContributivo: bool = True

class Dipendente_Schema(BaseModel):
    Cognome: str
    Nome: str
    CodiceFiscale: str
    DataNascita: datetime.date
    ComuneResidenza: str
    IBAN: Optional[str] = None

class Contratto_Schema(BaseModel):
    ID_Dipendente: int
    DataAssunzione: datetime.date
    DataCessazione: Optional[datetime.date] = None
    InquadramentoLivello: str
    TipoCCNL: str
    PercentualePartTime: float = 100.00

class VociRetributiveBase_Schema(BaseModel):
    ID_Contratto: int
    PagaBaseOrariaMensilizzata: float
    IndennitaContingenza: float = 0.00
    SuperminimoAssorbibile: float = 0.00

class Cedolino_Schema(BaseModel):
    ID_Contratto: int
    NumeroFoglio: str
    MeseCompetenza: datetime.date
    LordoInBusta: float = 0.00
    ContributiLavoratore: float = 0.00
    TrattenutaIRPEF: float = 0.00
    NettoDaPagare: float = 0.00

class DettaglioCedolino_Schema(BaseModel):
    ID_Cedolino: int
    CodiceVoce: str
    QuantitaOreGiorni: Optional[float] = None
    TariffaBase: Optional[float] = None
    ImportoProgressivo: float

class RegistriMaturazione_Schema(BaseModel):
    ID_Cedolino: int
    FerieMaturateMese: float
    FerieGoduteMese: float
    FerieResidueTotali: float
    TFR_MaturatoAnno: float