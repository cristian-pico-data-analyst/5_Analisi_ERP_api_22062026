import decimal
import datetime
import numpy as np
import pandas as pd
import pyodbc as odbc
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

# =========================================================================
# 0. CONFIGURAZIONE INIZIALE E CONNESSIONE
# =========================================================================

# Inizializziamo l'applicazione FastAPI. Il title apparirà nella documentazione /docs
app = FastAPI(title="ERP Payroll System - API Gateway")

# Parametri di connessione a SQL Server
server = r"CRIS\\SQLEXPRESS"
database = "ERP_Payroll_System"

# Stringa di connessione ODBC utilizzando l'autenticazione di Windows
STR_CON = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    f"SERVER={server};"
    f"DATABASE={database};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

def get_connection():
    """Crea e restituisce una nuova connessione al database per ogni richiesta API."""
    return odbc.connect(STR_CON)

def clean_dataframe_for_json(df: pd.DataFrame) -> list:
    """
    Funzione di supporto vitale per la conversione dei dati.
    Pandas estrae i dati da SQL Server in formati che il JSON nativo non supporta 
    (es. Decimali, Date specifiche, o valori vuoti 'NaN').
    Questa funzione cicla su ogni record e standardizza i dati per evitare l'Errore 500.
    """
    raw_records = df.to_dict(orient="records")
    clean_records = []
    
    for row in raw_records:
        clean_row = {}
        for key, val in row.items():
            if pd.isnull(val):
                clean_row[key] = None # Converte i nulli di SQL in null di JSON
            elif isinstance(val, decimal.Decimal):
                clean_row[key] = float(val) # Converte importi monetari in float
            elif isinstance(val, (datetime.date, datetime.datetime)):
                clean_row[key] = val.isoformat() # Converte le date in stringhe leggibili AAAA-MM-GG
            else:
                val_str = str(val).strip()
                # Intercetta e pulisce stringhe vuote generate in automatico da Pandas
                if val_str in ['nan', 'NaN', 'NaT', 'None', '<NA>']:
                    clean_row[key] = None
                else:
                    clean_row[key] = val
        clean_records.append(clean_row)
        
    return clean_records

# =========================================================================
# 1. SCHEMI PYDANTIC (Validazione del JSON in ingresso)
# =========================================================================
# Queste classi fanno da "scudo": bloccano le richieste HTTP se l'utente 
# invia dati del tipo sbagliato (es. testo invece di numeri) prima ancora di interrogare il DB.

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
    IBAN: Optional[str] = None # L'Optional permette a questo campo di essere nullo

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
    IndennitaContingenza: float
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


# =========================================================================
# 2. FLUSSO DI INSERIMENTO: DIZIONARIO VOCI 
# (Deve esistere prima di poter usare i codici nei cedolini)
# =========================================================================

@app.get("/api/config-voci", tags=["1. Dizionario Voci di Spesa"])
def get_all_voci():
    """Recupera l'intero dizionario delle voci di spesa ammesse."""
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM VW_API_ConfigVociSpesa_CRUD", conn)
        conn.close()
        return clean_dataframe_for_json(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/config-voci", status_code=201, tags=["1. Dizionario Voci di Spesa"])
def create_voce(payload: ConfigVociSpesa_Schema):
    """Crea una nuova voce nel dizionario aziendale."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO VW_API_ConfigVociSpesa_CRUD (CodiceVoce, DescrizioneVoce, TipoVoce, IsImponibileIRPEF, IsImponibileContributivo)
            VALUES (?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.CodiceVoce, payload.DescrizioneVoce, payload.TipoVoce, 
            payload.IsImponibileIRPEF, payload.IsImponibileContributivo
        ))
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": f"Voce {payload.CodiceVoce} creata"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 3. FLUSSO DI INSERIMENTO: ANAGRAFICA DIPENDENTI
# =========================================================================

@app.get("/api/dipendenti", tags=["2. Anagrafica Dipendenti"])
def get_all_dipendenti():
    """Elenco anagrafico base dei dipendenti."""
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM VW_API_Dipendenti_Read", conn)
        conn.close()
        return clean_dataframe_for_json(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/dipendenti", status_code=201, tags=["2. Anagrafica Dipendenti"])
def create_dipendente(payload: Dipendente_Schema):
    """Inserisce un nuovo dipendente e restituisce l'ID generato da SQL Server."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        # OUTPUT INSERTED raccoglie l'ID auto-incrementante appena creato
        query = """
            INSERT INTO VW_API_Dipendenti_CRUD (Cognome, Nome, CodiceFiscale, DataNascita, ComuneResidenza, IBAN)
            OUTPUT INSERTED.ID_Dipendente
            VALUES (?, ?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.Cognome, payload.Nome, payload.CodiceFiscale, 
            payload.DataNascita.isoformat(), payload.ComuneResidenza, payload.IBAN
        ))
        new_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()
        return {"stato": "Successo", "id_generato": new_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/dipendenti/{id_dipendente}", tags=["2. Anagrafica Dipendenti"])
def update_dipendente(id_dipendente: int, payload: Dipendente_Schema):
    """Aggiorna in blocco i dati anagrafici di un utente esistente."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            UPDATE VW_API_Dipendenti_CRUD
            SET Cognome = ?, Nome = ?, CodiceFiscale = ?, DataNascita = ?, ComuneResidenza = ?, IBAN = ?
            WHERE ID_Dipendente = ?
        """
        cursor.execute(query, (
            payload.Cognome, payload.Nome, payload.CodiceFiscale, 
            payload.DataNascita.isoformat(), payload.ComuneResidenza, payload.IBAN, 
            id_dipendente
        ))
        if cursor.rowcount == 0:
            conn.close()
            raise HTTPException(status_code=404, detail="Dipendente non trovato")
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Dipendente aggiornato"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/dipendenti/{id_dipendente}", tags=["2. Anagrafica Dipendenti"])
def delete_dipendente(id_dipendente: int):
    """Elimina un dipendente (i record correlati come contratti e cedolini verranno rimossi dal vincolo CASCADE)."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = "DELETE FROM VW_API_Dipendenti_CRUD WHERE ID_Dipendente = ?"
        cursor.execute(query, (id_dipendente,))
        if cursor.rowcount == 0:
            conn.close()
            raise HTTPException(status_code=404, detail="Dipendente non trovato")
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Dipendente cancellato"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 4. FLUSSO DI INSERIMENTO: CONTRATTI
# =========================================================================

@app.get("/api/contratti", tags=["3. Contratti di Lavoro"])
def get_all_contratti():
    """Elenco di tutti i contratti stipulati."""
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM VW_API_Contratti_CRUD", conn)
        conn.close()
        return clean_dataframe_for_json(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/contratti", status_code=201, tags=["3. Contratti di Lavoro"])
def create_contratto(payload: Contratto_Schema):
    """Lega un nuovo contratto a un ID_Dipendente esistente."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO VW_API_Contratti_CRUD (ID_Dipendente, DataAssunzione, DataCessazione, InquadramentoLivello, TipoCCNL, PercentualePartTime)
            OUTPUT INSERTED.ID_Contratto
            VALUES (?, ?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.ID_Dipendente, 
            payload.DataAssunzione.isoformat(), 
            payload.DataCessazione.isoformat() if payload.DataCessazione else None,
            payload.InquadramentoLivello, 
            payload.TipoCCNL, 
            payload.PercentualePartTime
        ))
        new_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()
        return {"stato": "Successo", "id_generato": new_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/contratti/{id_contratto}", tags=["3. Contratti di Lavoro"])
def update_contratto(id_contratto: int, payload: Contratto_Schema):
    """Modifica i parametri di un contratto specifico."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            UPDATE VW_API_Contratti_CRUD
            SET ID_Dipendente = ?, DataAssunzione = ?, DataCessazione = ?, InquadramentoLivello = ?, TipoCCNL = ?, PercentualePartTime = ?
            WHERE ID_Contratto = ?
        """
        cursor.execute(query, (
            payload.ID_Dipendente, 
            payload.DataAssunzione.isoformat(), 
            payload.DataCessazione.isoformat() if payload.DataCessazione else None,
            payload.InquadramentoLivello, 
            payload.TipoCCNL, 
            payload.PercentualePartTime,
            id_contratto
        ))
        if cursor.rowcount == 0:
            conn.close()
            raise HTTPException(status_code=404, detail="Contratto non trovato")
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Contratto aggiornato"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/contratti/{id_contratto}", tags=["3. Contratti di Lavoro"])
def delete_contratto(id_contratto: int):
    """Elimina il contratto."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = "DELETE FROM VW_API_Contratti_CRUD WHERE ID_Contratto = ?"
        cursor.execute(query, (id_contratto,))
        if cursor.rowcount == 0:
            conn.close()
            raise HTTPException(status_code=404, detail="Contratto non trovato")
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Contratto cancellato"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 5. FLUSSO DI INSERIMENTO: VOCI RETRIBUTIVE BASE
# (Si agganciano all'ID_Contratto)
# =========================================================================

@app.get("/api/voci-retributive", tags=["4. Voci Fisse (Paga Base)"])
def get_all_voci():
    """Elenco di tutte le voci retributive."""
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM VW_API_ConfigVociSpesa_CRUD", conn)
        conn.close()
        return clean_dataframe_for_json(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voci-retributive", status_code=201, tags=["4. Voci Fisse (Paga Base)"])
def create_voci_retributive(payload: VociRetributiveBase_Schema):
    """Imposta la paga base, indennità e superminimi per un contratto."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO VW_API_VociRetributiveBase_CRUD (ID_Contratto, PagaBaseOrariaMensilizzata, IndennitaContingenza, SuperminimoAssorbibile)
            VALUES (?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.ID_Contratto, payload.PagaBaseOrariaMensilizzata, 
            payload.IndennitaContingenza, payload.SuperminimoAssorbibile
        ))
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Elementi fissi associati al contratto."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 6. FLUSSO DI INSERIMENTO: CEDOLINI (TESTATE)
# =========================================================================

@app.get("/api/cedolini/lista", tags=["5. Elaborazione Cedolini (Testate)"])
def get_lista_cedolini():
    """Vista riepilogativa utile per dashboard o elenchi generali dei cedolini emessi."""
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM VW_API_Cedolini_List", conn)
        conn.close()
        return clean_dataframe_for_json(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/cedolini", status_code=201, tags=["5. Elaborazione Cedolini (Testate)"])
def create_cedolino(payload: Cedolino_Schema):
    """Crea la testata (il contenitore vuoto) della busta paga mensile."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO VW_API_Cedolini_CRUD (ID_Contratto, NumeroFoglio, MeseCompetenza, LordoInBusta, ContributiLavoratore, TrattenutaIRPEF, NettoDaPagare)
            OUTPUT INSERTED.ID_Cedolino
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.ID_Contratto, payload.NumeroFoglio, payload.MeseCompetenza.isoformat(), 
            payload.LordoInBusta, payload.ContributiLavoratore, payload.TrattenutaIRPEF, payload.NettoDaPagare
        ))
        new_id = cursor.fetchone()[0]
        conn.commit()
        conn.close()
        return {"stato": "Successo", "id_generato": new_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 7. FLUSSO DI INSERIMENTO: DETTAGLIO CEDOLINO & RATEI
# (Popolano il corpo e i contatori del cedolino)
# =========================================================================

@app.post("/api/cedolini/dettaglio", status_code=201, tags=["6. Dettaglio Busta e Ratei"])
def create_dettaglio_cedolino(payload: DettaglioCedolino_Schema):
    """
    Aggiunge una voce (es. Paga Ordinaria, Trattenute) dentro al cedolino.
    ATTENZIONE: Il CodiceVoce inviato deve esistere in /api/config-voci.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO VW_API_DettaglioCedolino_CRUD (ID_Cedolino, CodiceVoce, QuantitaOreGiorni, TariffaBase, ImportoProgressivo)
            VALUES (?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.ID_Cedolino, payload.CodiceVoce, payload.QuantitaOreGiorni, 
            payload.TariffaBase, payload.ImportoProgressivo
        ))
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Voce inserita nel cedolino."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/cedolini/ratei", status_code=201, tags=["6. Dettaglio Busta e Ratei"])
def create_registri_maturazione(payload: RegistriMaturazione_Schema):
    """Registra gli accantonamenti mensili di ferie e TFR maturati nel cedolino."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO VW_API_RegistriMaturazioneFerie_CRUD (ID_Cedolino, FerieMaturateMese, FerieGoduteMese, FerieResidueTotali, TFR_MaturatoAnno)
            VALUES (?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            payload.ID_Cedolino, payload.FerieMaturateMese, payload.FerieGoduteMese, 
            payload.FerieResidueTotali, payload.TFR_MaturatoAnno
        ))
        conn.commit()
        conn.close()
        return {"stato": "Successo", "messaggio": "Ratei mensili registrati."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 8. REPORTISTICA FINALE: LIBRO UNICO DEL LAVORO (LUL)
# (Gli endpoint analitici vanno alla fine, aggregano tutti i dati inseriti sopra)
# =========================================================================

@app.get("/api/hr/lul-cedolini", tags=["7. HR Analytics & Reportistica LUL"])
def get_libro_unico_lavoro():
    """Recupera l'intero Libro Unico del Lavoro per tutti i dipendenti validi."""
    try:
        conn = get_connection()
        df = pd.read_sql("SELECT * FROM VW_BustaPaga_LibroUnico", conn)
        conn.close()
        return clean_dataframe_for_json(df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/hr/lul-cedolini/{id_dipendente}", tags=["7. HR Analytics & Reportistica LUL"])
def get_libro_unico_lavoro_dipendente(id_dipendente: int):
    """
    Filtra il Libro Unico per un singolo dipendente. 
    L'API fa da ponte traduttivo tra l'ID Anagrafico e il Codice Fiscale usato nella Vista SQL.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # 1. Trova il CF tramite ID
        cursor.execute("SELECT CodiceFiscale FROM Dipendenti WHERE ID_Dipendente = ?", (id_dipendente,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail=f"Dipendente {id_dipendente} non trovato.")
            
        codice_fiscale = row[0]
        
        # 2. Interroga la vista LUL filtrandola dinamicamente
        query = "SELECT * FROM VW_BustaPaga_LibroUnico WHERE [Codice Fiscale] = ?"
        df = pd.read_sql(query, conn, params=[codice_fiscale])
        conn.close()
        
        # Se il DF è vuoto, significa che manca qualche pezzo nel flusso di inserimento (1 -> 7)
        if df.empty:
            raise HTTPException(status_code=404, detail="Nessun cedolino/dettaglio trovato per l'elaborazione del LUL.")
            
        return clean_dataframe_for_json(df)
        
    except HTTPException as http_err:
        raise http_err
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# 9. AVVIO SERVER INTEGRATO
# =========================================================================
if __name__ == "__main__":
    import uvicorn
    # Avvia l'infrastruttura di rete con hot-reload attivo per applicare le modifiche al volo
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)