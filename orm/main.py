# main.py
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

# Importiamo i moduli che abbiamo appena diviso!
from database import get_db, engine, Base
import models
import schemas

# Crea le tabelle nel DB se non esistono già (utile per sicurezza)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ERP Payroll System - API Gateway",
    description="Architettura a livelli con SQLAlchemy.",
    version="2.0.0"
)

# =========================================================================
# ENDPOINTS: DIZIONARIO VOCI 
# =========================================================================

@app.get("/api/config-voci", tags=["1. Dizionario Voci di Spesa"])
def get_all_voci(db: Session = Depends(get_db)):
    return db.query(models.ConfigVociSpesa).all()

@app.post("/api/config-voci", status_code=201, tags=["1. Dizionario Voci di Spesa"])
def create_voce(payload: schemas.ConfigVociSpesa_Schema, db: Session = Depends(get_db)):
    nuova_voce = models.ConfigVociSpesa(**payload.model_dump())
    db.add(nuova_voce)
    db.commit()
    return {"stato": "Successo", "messaggio": f"Voce {nuova_voce.CodiceVoce} creata"}

# =========================================================================
# ENDPOINTS: ANAGRAFICA DIPENDENTI
# =========================================================================

@app.get("/api/dipendenti", tags=["2. Anagrafica Dipendenti"])
def get_all_dipendenti(db: Session = Depends(get_db)):
    return db.query(models.Dipendente).all()

@app.post("/api/dipendenti", status_code=201, tags=["2. Anagrafica Dipendenti"])
def create_dipendente(payload: schemas.Dipendente_Schema, db: Session = Depends(get_db)):
    nuovo_dip = models.Dipendente(**payload.model_dump())
    db.add(nuovo_dip)
    db.commit()
    db.refresh(nuovo_dip)
    return {"stato": "Successo", "id_generato": nuovo_dip.ID_Dipendente}

@app.put("/api/dipendenti/{id_dipendente}", tags=["2. Anagrafica Dipendenti"])
def update_dipendente(id_dipendente: int, payload: schemas.Dipendente_Schema, db: Session = Depends(get_db)):
    dip = db.query(models.Dipendente).filter(models.Dipendente.ID_Dipendente == id_dipendente).first()
    if not dip:
        raise HTTPException(status_code=404, detail="Dipendente non trovato")
    for key, value in payload.model_dump().items():
        setattr(dip, key, value)
    db.commit()
    return {"stato": "Successo", "messaggio": "Dipendente aggiornato"}

@app.delete("/api/dipendenti/{id_dipendente}", tags=["2. Anagrafica Dipendenti"])
def delete_dipendente(id_dipendente: int, db: Session = Depends(get_db)):
    dip = db.query(models.Dipendente).filter(models.Dipendente.ID_Dipendente == id_dipendente).first()
    if not dip:
        raise HTTPException(status_code=404, detail="Dipendente non trovato")
    db.delete(dip)
    db.commit()
    return {"stato": "Successo", "messaggio": "Dipendente cancellato"}

# =========================================================================
# ENDPOINTS: CONTRATTI
# =========================================================================

@app.get("/api/contratti", tags=["3. Contratti di Lavoro"])
def get_all_contratti(db: Session = Depends(get_db)):
    return db.query(models.Contratto).all()

@app.post("/api/contratti", status_code=201, tags=["3. Contratti di Lavoro"])
def create_contratto(payload: schemas.Contratto_Schema, db: Session = Depends(get_db)):
    nuovo_contratto = models.Contratto(**payload.model_dump())
    db.add(nuovo_contratto)
    db.commit()
    db.refresh(nuovo_contratto)
    return {"stato": "Successo", "id_generato": nuovo_contratto.ID_Contratto}

@app.put("/api/contratti/{id_contratto}", tags=["3. Contratti di Lavoro"])
def update_contratto(id_contratto: int, payload: schemas.Contratto_Schema, db: Session = Depends(get_db)):
    contratto = db.query(models.Contratto).filter(models.Contratto.ID_Contratto == id_contratto).first()
    if not contratto:
        raise HTTPException(status_code=404, detail="Contratto non trovato")
    for key, value in payload.model_dump().items():
        setattr(contratto, key, value)
    db.commit()
    return {"stato": "Successo", "messaggio": "Contratto aggiornato"}

@app.delete("/api/contratti/{id_contratto}", tags=["3. Contratti di Lavoro"])
def delete_contratto(id_contratto: int, db: Session = Depends(get_db)):
    contratto = db.query(models.Contratto).filter(models.Contratto.ID_Contratto == id_contratto).first()
    if not contratto:
        raise HTTPException(status_code=404, detail="Contratto non trovato")
    db.delete(contratto)
    db.commit()
    return {"stato": "Successo", "messaggio": "Contratto cancellato"}

# =========================================================================
# ENDPOINTS: VOCI RETRIBUTIVE BASE
# =========================================================================

@app.get("/api/voci-retributive", tags=["4. Voci Fisse (Paga Base)"])
def get_all_voci_retributive(db: Session = Depends(get_db)):
    return db.query(models.VociRetributiveBase).all()

@app.post("/api/voci-retributive", status_code=201, tags=["4. Voci Fisse (Paga Base)"])
def create_voci_retributive(payload: schemas.VociRetributiveBase_Schema, db: Session = Depends(get_db)):
    nuova_voce = models.VociRetributiveBase(**payload.model_dump())
    db.add(nuova_voce)
    db.commit()
    return {"stato": "Successo", "messaggio": "Elementi fissi associati al contratto."}

# =========================================================================
# ENDPOINTS: CEDOLINI (TESTATE)
# =========================================================================

@app.get("/api/cedolini/lista", tags=["5. Elaborazione Cedolini (Testate)"])
def get_lista_cedolini(db: Session = Depends(get_db)):
    return db.query(models.Cedolino).all()

@app.post("/api/cedolini", status_code=201, tags=["5. Elaborazione Cedolini (Testate)"])
def create_cedolino(payload: schemas.Cedolino_Schema, db: Session = Depends(get_db)):
    nuovo_cedolino = models.Cedolino(**payload.model_dump())
    db.add(nuovo_cedolino)
    db.commit()
    db.refresh(nuovo_cedolino)
    return {"stato": "Successo", "id_generato": nuovo_cedolino.ID_Cedolino}

# =========================================================================
# ENDPOINTS: DETTAGLIO CEDOLINO & RATEI
# =========================================================================

@app.post("/api/cedolini/dettaglio", status_code=201, tags=["6. Dettaglio Busta e Ratei"])
def create_dettaglio_cedolino(payload: schemas.DettaglioCedolino_Schema, db: Session = Depends(get_db)):
    dettaglio = models.DettaglioCedolino(**payload.model_dump())
    db.add(dettaglio)
    db.commit()
    return {"stato": "Successo", "messaggio": "Voce inserita nel cedolino."}

@app.post("/api/cedolini/ratei", status_code=201, tags=["6. Dettaglio Busta e Ratei"])
def create_registri_maturazione(payload: schemas.RegistriMaturazione_Schema, db: Session = Depends(get_db)):
    ratei = models.RegistriMaturazione(**payload.model_dump())
    db.add(ratei)
    db.commit()
    return {"stato": "Successo", "messaggio": "Ratei mensili registrati."}

# =========================================================================
# REPORTISTICA FINALE: LIBRO UNICO DEL LAVORO (LUL)
# =========================================================================

@app.get("/api/hr/lul-cedolini", tags=["7. HR Analytics & Reportistica LUL"])
def get_libro_unico_lavoro(db: Session = Depends(get_db)):
    query = text("SELECT * FROM VW_BustaPaga_LibroUnico")
    risultato = db.execute(query).mappings().all()
    return [dict(row) for row in risultato]

@app.get("/api/hr/lul-cedolini/{id_dipendente}", tags=["7. HR Analytics & Reportistica LUL"])
def get_libro_unico_lavoro_dipendente(id_dipendente: int, db: Session = Depends(get_db)):
    dipendente = db.query(models.Dipendente).filter(models.Dipendente.ID_Dipendente == id_dipendente).first()
    if not dipendente:
        raise HTTPException(status_code=404, detail=f"Dipendente {id_dipendente} non trovato.")
    
    query = text("SELECT * FROM VW_BustaPaga_LibroUnico WHERE [Codice Fiscale] = :cf")
    risultato = db.execute(query, {"cf": dipendente.CodiceFiscale}).mappings().all()
    
    if not risultato:
        raise HTTPException(status_code=404, detail="Nessun cedolino/dettaglio trovato per l'elaborazione del LUL.")
    return [dict(row) for row in risultato]

# =========================================================================
# AVVIO SERVER INTEGRATO
# =========================================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)