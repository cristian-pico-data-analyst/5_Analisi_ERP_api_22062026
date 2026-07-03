# Report Tecnico: Architettura e Flusso Dati ERP Payroll System

## 1. Panoramica del Sistema

Il presente documento illustra l'architettura logica e funzionale del modulo Paghe (Payroll) del nuovo sistema ERP aziendale. Il backend è sviluppato in **Python (FastAPI)** e poggia su un database relazionale **Microsoft SQL Server**.

L'obiettivo principale dell'architettura è garantire l'**Integrità Referenziale** assoluta. Nessun dato può essere orfano: una busta paga non può esistere senza un contratto valido, e una voce di spesa non può essere inserita in un cedolino se non è preventivamente codificata nel dizionario aziendale.

---

## 2. Il Flusso Relazionale (La "Payroll Pipeline")

Il sistema è progettato per rifiutare l'inserimento di dati incompleti. Per generare correttamente il **Libro Unico del Lavoro (LUL)**, i dati devono essere inseriti seguendo una precisa gerarchia, che rispecchia i vincoli di Foreign Key del database.

La catena di inserimento si compone di 7 step obbligatori:

1. **Dizionario Voci:** Definizione delle regole fiscali della singola voce.
2. **Anagrafica:** Registrazione del dipendente.
3. **Contratti:** Associazione lavorativa.
4. **Voci Base:** Paga base e indennità fisse.
5. **Testata Cedolino:** Generazione del "contenitore" mensile.
6. **Dettaglio Cedolino:** Inserimento delle ore lavorate e trattenute.
7. **Ratei:** Registrazione accantonamenti (Ferie/TFR).

---

## 3. Esecuzione del Flusso (Esempio Pratico)

Di seguito viene illustrato il processo di assunzione e prima elaborazione paghe per un nuovo dipendente, documentando gli endpoint API utilizzati e i payload JSON.

### Step 1: Configurazione Voce nel Dizionario

Prima di poter pagare un'ora di lavoro, il sistema deve conoscere come trattarla fiscalmente.

* **Endpoint:** `POST /api/config-voci`
* **Payload:**

```json
{
  "CodiceVoce": "ORD_02",
  "DescrizioneVoce": "Lavoro Ordinario",
  "TipoVoce": "COMPETENZA",
  "IsImponibileIRPEF": true,
  "IsImponibileContributivo": true
}
```

### Step 2: Registrazione Anagrafica

Creazione del profilo base del lavoratore.

* **Endpoint:** `POST /api/dipendenti`
* **Payload:**

```json
{
  "Cognome": "Auditore",
  "Nome": "Ezio",
  "CodiceFiscale": "DTREZI59H24D612X",
  "DataNascita": "1959-06-24",
  "ComuneResidenza": "Firenze",
  "IBAN": "IT99F0306902110123456789012"
}
```

(Il sistema restituisce l'ID Dipendente generato, es. 34)


### Step 3: Generazione Contratto

Associazione del lavoratore a un Livello e a un CCNL.

* **Endpoint:** `POST /api/contratti`
* **Payload:**

```json
{
  "ID_Dipendente": 34,
  "DataAssunzione": "2026-06-01",
  "InquadramentoLivello": "Livello 3",
  "TipoCCNL": "Commercio",
  "PercentualePartTime": 100.00
}
```

(Il sistema restituisce l'ID Contratto generato, es. 32)

### Step 4: Assegnazione Elementi Fissi

Definizione della paga base oraria legata allo specifico contratto.

* **Endpoint:** `POST /api/voci-retributive`
* **Payload:**

```json
{
  "ID_Contratto": 32,
  "PagaBaseOrariaMensilizzata": 12.50,
  "IndennitaContingenza": 0.00,
  "SuperminimoAssorbibile": 0.00
}
```


### Step 5: Creazione Testata Cedolino

Generazione del documento contabile per il mese di competenza.

* **Endpoint:** `POST /api/cedolini`
* **Payload:**

```json
{
  "ID_Contratto": 32,
  "NumeroFoglio": "CED-202606-EZ",
  "MeseCompetenza": "2026-06-01",
  "LordoInBusta": 2000.00,
  "ContributiLavoratore": 183.80,
  "TrattenutaIRPEF": 350.20,
  "NettoDaPagare": 1466.00
}
```

(Il sistema restituisce l'ID Cedolino generato, es. 33)


### Step 6: Popolamento Dettaglio Busta

Inserimento della riga effettiva utilizzando il Codice Voce creato allo Step 1.

* **Endpoint:** `POST /api/cedolini/dettaglio`
* **Payload:**

```json
{
  "ID_Cedolino": 33,
  "CodiceVoce": "ORD_02",
  "QuantitaOreGiorni": 160.00,
  "TariffaBase": 12.50,
  "ImportoProgressivo": 2000.00
}
```

### Step 7: Registrazione Ratei

Chiusura del ciclo paghe con il salvataggio dei contatori mensili.

* **Endpoint:** `POST /api/cedolini/ratei`
* **Payload:**

```json
{
  "ID_Cedolino": 33,
  "FerieMaturateMese": 2.16,
  "FerieGoduteMese": 0.00,
  "FerieResidueTotali": 2.16,
  "TFR_MaturatoAnno": 148.15
}
```

## 4. Output Finale: L'estrazione HR Analytics (LUL)

Una volta che tutti i nodi relazionali sono stati popolati correttamente, il database è in grado di risolvere i complessi `INNER JOIN` richiesti dalle normative sul lavoro.

L'estrazione avviene in modo istantaneo tramite l'endpoint:
`GET /api/hr/lul-cedolini/{id_dipendente}`

Il sistema traduce la gerarchia complessa in un dataset  **"piatto" (denormalizzato)** . Questo formato JSON è immediatamente pronto per essere agganciato a dashboard aziendali, strumenti di Business Intelligence o fogli di calcolo per l'esportazione verso i consulenti del lavoro. Il processo automatico di pulizia dei dati lato backend garantisce inoltre la totale assenza di errori di formattazione (`null`, `NaN` o stringhe non valide).
