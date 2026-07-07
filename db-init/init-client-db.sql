CREATE TABLE IF NOT EXISTS tickets (
    id UUID PRIMARY KEY,
    id_utente TEXT NOT NULL,
    testo TEXT NOT NULL,
    timestamp_creazione TIMESTAMP NOT NULL DEFAULT now(),
    stato TEXT NOT NULL DEFAULT 'aperto',
    risposta_testo TEXT,
    timestamp_risposta TIMESTAMP
);
