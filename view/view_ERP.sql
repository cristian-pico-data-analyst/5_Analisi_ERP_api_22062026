-- =========================================================================
-- 1. VISTA: Costo del Lavoro per CCNL
-- =========================================================================
CREATE VIEW VW_Analisi_Costo_Lavoro
AS
    /* ANALISI DEL COSTO DEL LAVORO PER CCNL
  Aggregazione per tipologia contrattuale per ottenere:
  - Organico (totale dipendenti)
  - Monte stipendi mensile (Lordo e Netto)
  - Incidenza % media del cuneo fiscale
*/
    SELECT
        c.TipoCCNL AS [Tipologia di CCNL],
        COUNT(DISTINCT c.ID_Dipendente) AS [Numero Dipendenti],

        -- Analisi relativo ai Lordi
        FORMAT(AVG(ced.LordoInBusta), 'C', 'it-IT') AS [Media Lordo in Busta],
        FORMAT(SUM(ced.LordoInBusta), 'C', 'it-IT') AS [Totale Lordo Mese],
        FORMAT(MAX(ced.LordoInBusta), 'C', 'it-IT') AS [Massimo Lordo Mese],
        FORMAT(MIN(ced.LordoInBusta), 'C', 'it-IT') AS [Minimo Lordo Mese],

        -- Analisi relativo ai Netti
        FORMAT(AVG(ced.NettoDaPagare), 'C', 'it-IT') AS [Media Netto da Pagare],
        FORMAT(SUM(ced.NettoDaPagare), 'C', 'it-IT') AS [Totale Netto Mese],
        FORMAT(MAX(ced.NettoDaPagare), 'C', 'it-IT') AS [Massimo Netto Mese],
        FORMAT(MIN(ced.NettoDaPagare), 'C', 'it-IT') AS [Minimo Netto Mese],

        CONCAT(CAST(ROUND((SUM(ced.LordoInBusta) - SUM(ced.NettoDaPagare)) / SUM(ced.LordoInBusta) * 100, 2) AS DECIMAL(5,2)), ' %') AS [Percentuale Cuneo Fiscale]
    FROM Contratti c
        JOIN Cedolini ced ON c.ID_Contratto = ced.ID_Contratto
    GROUP BY c.TipoCCNL;
GO

-- =========================================================================
-- 2. VISTA: Elenco Dettagliato Dipendenti Attivi
-- =========================================================================
CREATE VIEW VW_Elenco_Dipendenti_Attivi
AS
    /* ELENCO DETTAGLIATO DIPENDENTI ATTIVI
   Estrazione dell'anagrafica di base unita ai dati contrattuali.
   Filtra solo il personale attualmente in forza (DataCessazione NULL).
*/
    SELECT
        (d.Nome + ' ' + d.Cognome) AS [Nome Completo],
        c.TipoCCNL AS [Tipologia di CCNL],
        c.InquadramentoLivello AS [Livello]
    FROM Dipendenti d
        JOIN Contratti c ON d.ID_Dipendente = c.ID_Dipendente
    WHERE c.DataCessazione IS NULL;
GO

-- =========================================================================
-- 3. VISTA: Mappatura Demografica Aziendale
-- =========================================================================
CREATE VIEW VW_Mappatura_Demografica
AS
    /* MAPPATURA DEMOGRAFICA AZIENDALE
   Aggregazione del personale attivo ripartito per CCNL e Livello.
   Per ogni cluster vengono calcolati:
   - Totale organico (Headcount)
   - Età media delle risorse
   - Incidenza dei contratti part-time
*/
    SELECT
        c.TipoCCNL AS [Tipologia di CCNL],
        c.InquadramentoLivello AS [Livello],
        COUNT(d.ID_Dipendente) AS [Totale Risorse],
        ROUND(AVG(DATEDIFF(YEAR, d.DataNascita, GETDATE())), 1) AS [Eta Media],
        SUM(CASE WHEN c.PercentualePartTime < 100.00 THEN 1 ELSE 0 END) AS [Numero Part-Time]
    FROM Dipendenti d
        JOIN Contratti c ON d.ID_Dipendente = c.ID_Dipendente
    WHERE c.DataCessazione IS NULL
    -- Solo dipendenti attivi
    GROUP BY c.TipoCCNL, c.InquadramentoLivello;
GO

-- =========================================================================
-- 4. VISTA: Passività Aziendali (Ferie e TFR)
-- =========================================================================
CREATE VIEW VW_Analisi_Passivita_Aziendali
AS
    /* ANALISI DELLE PASSIVITA' AZIENDALI (FERIE E TFR)
   Valutazione del debito accumulato dall'azienda verso i dipendenti attivi.
   Raggruppa per CCNL e calcola il debito ferie e TFR.
*/
    SELECT
        c.TipoCCNL AS [Tipologia di CCNL],
        COUNT(DISTINCT d.ID_Dipendente) AS [Dipendenti Coinvolti],

        SUM(r.FerieResidueTotali) AS [Monte Ferie Residue],
        FORMAT(SUM(r.TFR_MaturatoAnno), 'C', 'it-IT') AS [Totale Accantonamento TFR]
    FROM Dipendenti d
        JOIN Contratti c ON d.ID_Dipendente = c.ID_Dipendente
        JOIN Cedolini ced ON c.ID_Contratto = ced.ID_Contratto
        JOIN Registri_Maturazione_Ferie r ON ced.ID_Cedolino = r.ID_Cedolino
    WHERE c.DataCessazione IS NULL
        AND ced.MeseCompetenza = '2026-05-01'
    GROUP BY c.TipoCCNL;
GO

-- =========================================================================
-- 5. VISTA: Tasso Smaltimento Ferie
-- =========================================================================
CREATE VIEW VW_Tasso_Smaltimento_Ferie
AS
    /* ANALISI TASSO DI SMALTIMENTO FERIE
   Confronto tra le ferie maturate e quelle effettivamente godute nel mese.
*/
    SELECT
        c.TipoCCNL AS [Tipologia di CCNL],
        SUM(rmf.FerieMaturateMese) AS [Totale Ferie Maturate],
        SUM(rmf.FerieGoduteMese) AS [Totale Ferie Godute],

        CONCAT(
        CAST(
            ISNULL((SUM(rmf.FerieGoduteMese) / NULLIF(SUM(rmf.FerieMaturateMese), 0)) * 100, 0) 
        AS DECIMAL(5,2)), 
    ' %') AS [Tasso Smaltimento Mensile],

        SUM(rmf.FerieResidueTotali) AS [Debito Ferie Residue]
    FROM Contratti c
        JOIN Cedolini ced ON c.ID_Contratto = ced.ID_Contratto
        JOIN Registri_Maturazione_Ferie rmf ON ced.ID_Cedolino = rmf.ID_Cedolino
    GROUP BY c.TipoCCNL;
GO

-- =========================================================================
-- 6. VISTA: Assenteismo vs Straordinari
-- =========================================================================
CREATE VIEW VW_Assenteismo_Vs_Straordinari
AS
    /* ANALISI ASSENTEISMO VS STRAORDINARI
   Confronto tra le ore di lavoro extra (Straordinari) e le assenze (Malattia/Permessi).
*/
    SELECT
        c.InquadramentoLivello AS [Livello],
        COUNT(DISTINCT c.ID_Dipendente) AS [Dipendenti Coinvolti],

        SUM(CASE WHEN dc.CodiceVoce IN ('8002', '8003', '8004') THEN dc.QuantitaOreGiorni ELSE 0.00 END) AS [Ore Straordinario Totali],
        SUM(CASE WHEN dc.CodiceVoce IN ('9001', '9002', '8602') THEN dc.QuantitaOreGiorni ELSE 0.00 END) AS [Ore/Giorni Assenza],
        FORMAT(SUM(CASE WHEN dc.CodiceVoce IN ('8002', '8003', '8004') THEN dc.ImportoProgressivo ELSE 0.00 END), 'C', 'it-IT') AS [Costo Straordinari]
    FROM Contratti c
        JOIN Cedolini ced ON c.ID_Contratto = ced.ID_Contratto
        JOIN Dettaglio_Cedolino dc ON ced.ID_Cedolino = dc.ID_Cedolino
        JOIN Config_Voci_Spesa cvs ON dc.CodiceVoce = cvs.CodiceVoce
    WHERE ced.MeseCompetenza = '2026-05-01'
    GROUP BY c.InquadramentoLivello;
GO

-- =========================================================================
-- 7. VISTA: Analisi dei Superminimi
-- =========================================================================
CREATE VIEW VW_Analisi_Superminimi
AS
    /* ANALISI DEI SUPERMINIMI (RETENTION E MERITOCRAZIA)
   Mappatura dell'erogazione del "Superminimo Assorbibile" raggruppata per livello.
*/
    SELECT
        c.InquadramentoLivello AS [Livello],
        COUNT(c.ID_Dipendente) AS [Totale Dipendenti],

        SUM(CASE WHEN vrb.SuperminimoAssorbibile > 0 THEN 1 ELSE 0 END) AS [Beneficiari Superminimo],
        FORMAT(AVG(CASE WHEN vrb.SuperminimoAssorbibile > 0 THEN vrb.SuperminimoAssorbibile ELSE NULL END), 'C', 'it-IT') AS [Superminimo Medio (sui beneficiari)],
        FORMAT(SUM(vrb.SuperminimoAssorbibile), 'C', 'it-IT') AS [Costo Mensile Superminimi]
    FROM Contratti c
        JOIN Voci_Retributive_Base vrb ON c.ID_Contratto = vrb.ID_Contratto
    WHERE c.DataCessazione IS NULL
    GROUP BY c.InquadramentoLivello;
GO

-- =========================================================================
-- 8. VISTA: Forchetta Retributiva
-- =========================================================================
CREATE VIEW VW_Forchetta_Retributiva
AS
    /* ANALISI DELLA FORCHETTA RETRIBUTIVA (EQUITÀ INTERNA)
   Valutazione del divario salariale base all'interno di ogni CCNL.
*/
    SELECT
        c.TipoCCNL AS [Tipologia di CCNL],
        COUNT(c.ID_Contratto) AS [Contratti Attivi],

        FORMAT(MIN(vrb.PagaBaseOrariaMensilizzata), 'C', 'it-IT') AS [Stipendio Base Minimo],
        FORMAT(MAX(vrb.PagaBaseOrariaMensilizzata), 'C', 'it-IT') AS [Stipendio Base Massimo],
        FORMAT(AVG(vrb.PagaBaseOrariaMensilizzata), 'C', 'it-IT') AS [Stipendio Base Medio],
        FORMAT(MAX(vrb.PagaBaseOrariaMensilizzata) - MIN(vrb.PagaBaseOrariaMensilizzata), 'C', 'it-IT') AS [Forchetta Retributiva (Gap)]
    FROM Contratti c
        JOIN Voci_Retributive_Base vrb ON c.ID_Contratto = vrb.ID_Contratto
    WHERE c.DataCessazione IS NULL
    GROUP BY c.TipoCCNL;
GO

-- =========================================================================
-- 9. VISTA OPERATIVA: Busta Paga / Libro Unico del Lavoro (LUL)
-- =========================================================================
CREATE VIEW VW_BustaPaga_LibroUnico
AS
    /* GENERAZIONE CEDOLINO LUL
   Appiattisce le 7 tabelle del database in una vista denormalizzata,
   pronta per alimentare la stampa PDF o lo strumento di reportistica.
   Smista in automatico gli importi tra la colonna "Competenze" e "Trattenute".
*/
    SELECT
        -- SEZIONE A: Intestazione (Dati anagrafici e contrattuali)
        ced.NumeroFoglio AS [Numero Cedolino],
        ced.MeseCompetenza AS [Mese Competenza],
        (d.Cognome + ' ' + d.Nome) AS [Dipendente],
        d.CodiceFiscale AS [Codice Fiscale],
        d.IBAN,
        c.TipoCCNL AS [CCNL Applicato],
        c.InquadramentoLivello AS [Livello],
        c.PercentualePartTime AS [% Part-Time],

        -- Elementi Fissi in alto a destra nel cedolino
        vrb.PagaBaseOrariaMensilizzata AS [Paga Base Mensile],
        vrb.IndennitaContingenza AS [Contingenza],
        vrb.SuperminimoAssorbibile AS [Superminimo],

        -- SEZIONE B: Corpo Centrale (Dettaglio voci del mese)
        cvs.CodiceVoce AS [Codice Voce],
        cvs.DescrizioneVoce AS [Descrizione Voce],
        dc.QuantitaOreGiorni AS [Quantita (Ore/Giorni)],
        dc.TariffaBase AS [Tariffa Unitaria],

        -- Smistamento: Se è una competenza/rimborso finisce nella colonna di sinistra, altrimenti 0
        CASE 
        WHEN cvs.TipoVoce IN ('COMPETENZA', 'ASSEGNO_ESENTASSE') 
        THEN dc.ImportoProgressivo ELSE 0.00 
    END AS [Importo Competenza],

        -- Smistamento: Se è una trattenuta/tassa/detrazione finisce nella colonna di destra, altrimenti 0
        CASE 
        WHEN cvs.TipoVoce IN ('TRATTENUTA_FISCALE', 'TRATTENUTA_CONTRIBUTO', 'DETRAZIONE') 
        THEN dc.ImportoProgressivo ELSE 0.00 
    END AS [Importo Trattenuta],

        -- SEZIONE C: Piede del Cedolino (Totali e Progressivi)
        ced.LordoInBusta AS [Totale Lordo],
        ced.NettoDaPagare AS [Netto in Busta],
        rmf.FerieMaturateMese AS [Ferie Maturate Mese],
        rmf.FerieResidueTotali AS [Ferie Residue Totali],
        rmf.TFR_MaturatoAnno AS [TFR Accantonato Anno]

    FROM Cedolini ced
        JOIN Contratti c ON ced.ID_Contratto = c.ID_Contratto
        JOIN Dipendenti d ON c.ID_Dipendente = d.ID_Dipendente
        JOIN Voci_Retributive_Base vrb ON c.ID_Contratto = vrb.ID_Contratto
        JOIN Dettaglio_Cedolino dc ON ced.ID_Cedolino = dc.ID_Cedolino
        JOIN Config_Voci_Spesa cvs ON dc.CodiceVoce = cvs.CodiceVoce
        JOIN Registri_Maturazione_Ferie rmf ON ced.ID_Cedolino = rmf.ID_Cedolino
GO

/* 
   VIEW 10: ANALISI FTE (Full-Time Equivalent) E HEADCOUNT
   
   Questa vista calcola la forza lavoro effettiva a disposizione dell'azienda, 
   separando il numero fisico di dipendenti (Headcount) dagli equivalenti a tempo pieno (FTE).
   La logica somma le percentuali di part-time per restituire il volume reale
   della forza lavoro produttiva.
   
   Output raggruppato: Su base mensile (Anno-Mese).
   Utilizzo: Dashboard Direzionali, Pianificazione Organico, Controllo di Gestione.
*/
CREATE VIEW VW_10_Analisi_FTE
AS
    SELECT
        -- Raggruppiamo per mese e anno (es. 2026-05) per avere un trend temporale pulito
        FORMAT(ced.MeseCompetenza, 'yyyy-MM') AS [Mese Competenza],

        -- Conta le teste fisiche uniche (evita doppioni in caso di cedolini multipli nello stesso mese)
        COUNT(DISTINCT c.ID_Dipendente) AS [Headcount Fisico],

        -- Calcola la forza lavoro effettiva (FTE) dividendo la percentuale per 100
        SUM(c.PercentualePartTime / 100.0) AS [FTE (Forza Lavoro Effettiva)]

    FROM Cedolini ced
        JOIN Contratti c ON ced.ID_Contratto = c.ID_Contratto
    GROUP BY FORMAT(ced.MeseCompetenza, 'yyyy-MM');
GO

/* 
   VIEW 11: ONERI SOCIALI E COSTO AZIENDALE CONSOLIDATO
   
   Questa vista calcola il costo del lavoro reale (Total Cost of Employment) per l'azienda.
   Oltre al lordo in busta, stima gli oneri sociali a carico dell'impresa (INPS 30%) 
   e l'accantonamento TFR mensile (Lordo / 13.5), restituendo l'esborso finanziario totale.
   
   Output: Dettaglio per singolo cedolino.
   Utilizzo: Analisi di bilancio, Controllo di Gestione, Dashboard Finance.
*/
CREATE VIEW VW_11_Oneri_Sociali_Costo_Aziendale
AS
    SELECT
        ced.ID_Cedolino,
        FORMAT(ced.MeseCompetenza, 'yyyy-MM') AS [Mese Competenza],
        (d.Cognome + ' ' + d.Nome) AS [Dipendente],
        c.TipoCCNL AS [CCNL],

        -- 1. Costo Base (Il lordo in busta del dipendente)
        ced.LordoInBusta AS [Lordo Dipendente],

        -- 2. Calcolo Contributi INPS a carico Azienda (Stima media al 30%)
        ROUND(ced.LordoInBusta * 0.30, 2) AS [Oneri Sociali INPS Azienda],

        -- 3. Calcolo Accantonamento TFR Mensile (Lordo / 13.5)
        ROUND(ced.LordoInBusta / 13.5, 2) AS [Accantonamento TFR Mese],

        -- 4. KPI FINALE: Il Costo Aziendale Totale (Lordo + INPS ditta + TFR)
        ROUND(
        ced.LordoInBusta + (ced.LordoInBusta * 0.30) + (ced.LordoInBusta / 13.5), 2
    ) AS [Costo Aziendale Totale]

    FROM Cedolini ced
        JOIN Contratti c ON ced.ID_Contratto = c.ID_Contratto
        JOIN Dipendenti d ON c.ID_Dipendente = d.ID_Dipendente;
GO

/* VIEW 12: INCIDENZA PERCENTUALE DEL CUNEO FISCALE
   
   Questa vista calcola quanto pesano le trattenute (Fisco e INPS) 
   sul lordo del dipendente. Utilizza la tecnica della Conditional Aggregation 
   per isolare le voci di spesa relative a tasse e contributi direttamente 
   dal corpo del cedolino, calcolando l'incidenza percentuale.
   
   Output: Dettaglio per singolo cedolino.
   Utilizzo: Analisi HR, Monitoraggio Tassazione, Reportistica Netto/Lordo.
*/
CREATE VIEW VW_Incidenza_Cuneo_Fiscale
AS
    SELECT
        ced.ID_Cedolino,
        FORMAT(ced.MeseCompetenza, 'yyyy-MM') AS [Mese Competenza],
        (d.Cognome + ' ' + d.Nome) AS [Dipendente],
        c.TipoCCNL AS [CCNL],
        ced.LordoInBusta AS [Lordo Aziendale],
        SUM(CASE WHEN cvs.TipoVoce IN ('TRATTENUTA_FISCALE', 'TRATTENUTA_CONTRIBUTO') THEN dc.ImportoProgressivo ELSE 0.00 END) AS [Trattenute Totali (Stato/INPS)],
        ROUND((SUM(CASE WHEN cvs.TipoVoce IN ('TRATTENUTA_FISCALE', 'TRATTENUTA_CONTRIBUTO') THEN dc.ImportoProgressivo ELSE 0.00 END) / NULLIF(ced.LordoInBusta, 0)) * 100, 2) AS [% Incidenza Cuneo su Lordo],
        ced.NettoDaPagare AS [Netto in Tasca]
    FROM Cedolini ced
        JOIN Contratti c ON ced.ID_Contratto = c.ID_Contratto
        JOIN Dipendenti d ON c.ID_Dipendente = d.ID_Dipendente
        LEFT JOIN Dettaglio_Cedolino dc ON ced.ID_Cedolino = dc.ID_Cedolino
        LEFT JOIN Config_Voci_Spesa cvs ON dc.CodiceVoce = cvs.CodiceVoce
    GROUP BY 
        ced.ID_Cedolino, ced.MeseCompetenza, d.Cognome, d.Nome, c.TipoCCNL, ced.LordoInBusta, ced.NettoDaPagare;
GO

-- =========================================================================
-- 13 VISTA: Calcolo Età Attuale Dipendenti
-- =========================================================================
CREATE VIEW VW_Eta_Dipendenti
AS
    /* 
   CALCOLO ETÀ ESATTA DIPENDENTI
   Questa vista restituisce l'anagrafica di base dei dipendenti
   calcolando l'età esatta e aggiornata al giorno corrente, 
   tenendo conto se il compleanno è già passato o meno nell'anno in corso.
*/
    SELECT
        ID_Dipendente,
        Nome,
        Cognome,

        -- Calcolo esatto dell'età
        DATEDIFF(YEAR, DataNascita, GETDATE()) - 
    CASE
        WHEN DATEADD(YEAR, DATEDIFF(YEAR, DataNascita, GETDATE()), DataNascita) > GETDATE()
        THEN 1
        ELSE 0
    END AS [Eta Attuale]

    FROM Dipendenti;
GO


-- =========================================================================
-- 14. VISTA: Report di Previsione Liquidazione (Accruals)
-- =========================================================================
CREATE VIEW VW_13_Previsione_Liquidazione_Accruals
AS
    /* REPORT DI PREVISIONE LIQUIDAZIONE E ACCRUALS (DEBITO LATENTE)
   
   Obiettivo: Calcolare il debito latente dell'azienda verso i dipendenti.
   Trasforma il monte ferie (espresso in ore) in un valore economico (Euro) 
   e vi somma il fondo TFR accantonato, mostrando l'esposizione finanziaria totale 
   (Accruals) da tenere a bilancio.
   
   Output: Dettaglio per singolo dipendente e mese di competenza.
*/
    SELECT
        ced.ID_Cedolino,
        FORMAT(ced.MeseCompetenza, 'yyyy-MM') AS [Mese Competenza],
        (d.Cognome + ' ' + d.Nome) AS [Dipendente],
        c.TipoCCNL AS [CCNL],
        c.InquadramentoLivello AS [Livello],

        -- 1. Il Fondo TFR (già un valore economico)
        rmf.TFR_MaturatoAnno AS [Fondo TFR Accantonato],

        -- 2. Monetizzazione delle Ferie
        rmf.FerieResidueTotali AS [Ferie Residue (Ore)],
        ROUND((vrb.PagaBaseOrariaMensilizzata / 168.0), 2) AS [Costo Orario Stimato],

        -- Moltiplichiamo le ore residue per il costo orario
        ROUND(rmf.FerieResidueTotali * (vrb.PagaBaseOrariaMensilizzata / 168.0), 2) AS [Debito Ferie Monetizzato],

        -- 3. KPI FINALE: Debito Totale Latente (TFR + Ferie da liquidare)
        ROUND(
        rmf.TFR_MaturatoAnno + (rmf.FerieResidueTotali * (vrb.PagaBaseOrariaMensilizzata / 168.0)), 2
    ) AS [Esposizione Finanziaria Totale]

    FROM Contratti c
        JOIN Dipendenti d ON c.ID_Dipendente = d.ID_Dipendente
        JOIN Voci_Retributive_Base vrb ON c.ID_Contratto = vrb.ID_Contratto
        JOIN Cedolini ced ON c.ID_Contratto = ced.ID_Contratto
        JOIN Registri_Maturazione_Ferie rmf ON ced.ID_Cedolino = rmf.ID_Cedolino

    -- Filtriamo solo per il personale attualmente in forza (escludendo i cessati)
    WHERE c.DataCessazione IS NULL;
GO

-- =========================================================================
-- 15. VISTA: Analisi ESG e Diversity (Gender Pay Gap)
-- =========================================================================
CREATE VIEW VW_ESG_Gender_Pay_Gap
AS
    /* ANALISI ESG E DIVERSITY: GENDER PAY GAP
   Analisi calcolata estraendo il sesso dal 10° carattere del Codice Fiscale.
   Il sistema identifica come Femmina i soggetti il cui giorno di nascita 
   (caratteri 10 e 11 del CF) è > 40.
*/
    SELECT
        c.TipoCCNL AS [CCNL],
        c.InquadramentoLivello AS [Livello],

        -- 1. Mappatura Organico (Derivata dal CF: se gg > 40 è Donna, altrimenti Uomo)
        SUM(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) < 40 THEN 1 ELSE 0 END) AS [Organico Uomini],
        SUM(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) > 40 THEN 1 ELSE 0 END) AS [Organico Donne],

        -- 2. Retribuzione Base Media
        FORMAT(AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) < 40 THEN vrb.PagaBaseOrariaMensilizzata ELSE NULL END), 'C', 'it-IT') AS [Media Base Uomini],
        FORMAT(AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) > 40 THEN vrb.PagaBaseOrariaMensilizzata ELSE NULL END), 'C', 'it-IT') AS [Media Base Donne],

        -- 3. KPI ESG: Gender Pay Gap (%)
        CONCAT(
        CAST(
            ISNULL(
                ((AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) < 40 THEN vrb.PagaBaseOrariaMensilizzata ELSE NULL END) - 
                  AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) > 40 THEN vrb.PagaBaseOrariaMensilizzata ELSE NULL END)) / 
                 NULLIF(AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) < 40 THEN vrb.PagaBaseOrariaMensilizzata ELSE NULL END), 0)) * 100, 
            0) 
        AS DECIMAL(5,2)), 
    ' %') AS [Gender Pay Gap (%)],

        -- 4. Media Superminimi
        FORMAT(AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) < 40 AND vrb.SuperminimoAssorbibile > 0 THEN vrb.SuperminimoAssorbibile ELSE NULL END), 'C', 'it-IT') AS [Media Superminimo Uomini],
        FORMAT(AVG(CASE WHEN CAST(SUBSTRING(d.CodiceFiscale, 10, 2) AS INT) > 40 AND vrb.SuperminimoAssorbibile > 0 THEN vrb.SuperminimoAssorbibile ELSE NULL END), 'C', 'it-IT') AS [Media Superminimo Donne]

    FROM Contratti c
        JOIN Dipendenti d ON c.ID_Dipendente = d.ID_Dipendente
        JOIN Voci_Retributive_Base vrb ON c.ID_Contratto = vrb.ID_Contratto
    WHERE c.DataCessazione IS NULL
    GROUP BY c.TipoCCNL, c.InquadramentoLivello;
GO

