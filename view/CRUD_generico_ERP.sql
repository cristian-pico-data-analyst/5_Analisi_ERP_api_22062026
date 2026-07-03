USE ERP_Payroll_System;
GO

-- =========================================================================
-- SEZIONE 1: VISTE DI LETTURA COMPLESSA (GET / API READ)
-- =========================================================================

/*
Vista per Lista e Dettaglio Anagrafico + Contratto Attivo.
Unifica l'anagrafica con il contratto corrente (se esistente).
*/
CREATE VIEW VW_API_Dipendenti_Read
AS
SELECT 
    d.ID_Dipendente         AS [id_dipendente],
    d.Cognome                AS [cognome],
    d.Nome                   AS [nome],
    d.CodiceFiscale          AS [codice_fiscale],
    d.DataNascita            AS [data_nascita],
    d.ComuneResidenza        AS [comune_residenza],
    d.IBAN                   AS [iban],
    -- Dati dell'ultimo contratto attivo (se presente)
    c.ID_Contratto           AS [id_contratto_attivo],
    c.TipoCCNL               AS [ccnl_attuale],
    c.InquadramentoLivello   AS [livello_attuale],
    c.PercentualePartTime    AS [part_time_percentuale],
    c.DataAssunzione         AS [data_assunzione]
FROM Dipendenti d
LEFT JOIN Contratti c ON d.ID_Dipendente = c.ID_Dipendente AND c.DataCessazione IS NULL;
GO

/*
Vista per Hub Centrale di Reportistica ed Elenchi.
Fornisce il payload ideale per la lista dei cedolini emessi.
*/
CREATE VIEW VW_API_Cedolini_List
AS
SELECT 
    ced.ID_Cedolino       AS [id_cedolino],
    ced.NumeroFoglio      AS [numero_cedolino],
    FORMAT(ced.MeseCompetenza, 'yyyy-MM') AS [mese_competenza],
    d.ID_Dipendente       AS [id_dipendente],    
    (d.Cognome + ' ' + d.Nome) AS [nominativo_dipendente],
    c.TipoCCNL            AS [ccnl],
    ced.LordoInBusta      AS [lordo],
    ced.ContributiLavoratore AS [contributi],
    ced.TrattenutaIRPEF   AS [irpef],
    ced.NettoDaPagare     AS [netto]
FROM Cedolini ced
JOIN Contratti c ON ced.ID_Contratto = c.ID_Contratto
JOIN Dipendenti d ON c.ID_Dipendente = d.ID_Dipendente;
GO


-- =========================================================================
-- SEZIONE 2: VISTE CRUD A TABELLA SINGOLA (POST, PUT, DELETE)
-- =========================================================================

-- 1. CRUD Dipendenti
CREATE VIEW VW_API_Dipendenti_CRUD
AS
SELECT 
    ID_Dipendente,
    Cognome,
    Nome,
    CodiceFiscale,
    DataNascita,
    ComuneResidenza,
    IBAN
FROM Dipendenti;
GO

-- 2. CRUD Contratti
CREATE VIEW VW_API_Contratti_CRUD
AS
SELECT 
    ID_Contratto,
    ID_Dipendente,
    DataAssunzione,
    DataCessazione,
    InquadramentoLivello,
    TipoCCNL,
    PercentualePartTime
FROM Contratti;
GO

-- 3. CRUD Configurazione Voci Spesa (Dizionario)
CREATE VIEW VW_API_ConfigVociSpesa_CRUD
AS
SELECT 
    CodiceVoce,
    DescrizioneVoce,
    TipoVoce,
    IsImponibileIRPEF,
    IsImponibileContributivo
FROM Config_Voci_Spesa;
GO

-- 4. CRUD Voci Retributive Base (Elementi Fissi)
CREATE VIEW VW_API_VociRetributiveBase_CRUD
AS
SELECT 
    ID_Contratto,
    PagaBaseOrariaMensilizzata,
    IndennitaContingenza,
    SuperminimoAssorbibile
FROM Voci_Retributive_Base;
GO

-- 5. CRUD Cedolini (Testate)
CREATE VIEW VW_API_Cedolini_CRUD
AS
SELECT 
    ID_Cedolino,
    ID_Contratto,
    NumeroFoglio,
    MeseCompetenza,
    LordoInBusta,
    ContributiLavoratore,
    TrattenutaIRPEF,
    NettoDaPagare
FROM Cedolini;
GO

-- 6. CRUD Dettaglio Cedolino (Righe Atomiche)
CREATE VIEW VW_API_DettaglioCedolino_CRUD
AS
SELECT 
    ID_Dettaglio,
    ID_Cedolino,
    CodiceVoce,
    QuantitaOreGiorni,
    TariffaBase,
    ImportoProgressivo
FROM Dettaglio_Cedolino;
GO

-- 7. CRUD Registri Maturazione (Ferie e TFR)
CREATE VIEW VW_API_RegistriMaturazioneFerie_CRUD
AS
SELECT 
    ID_Cedolino,
    FerieMaturateMese,
    FerieGoduteMese,
    FerieResidueTotali,
    TFR_MaturatoAnno
FROM Registri_Maturazione_Ferie;
GO