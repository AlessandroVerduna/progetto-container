CREATE TABLE IF NOT EXISTS tickets (
    id UUID PRIMARY KEY,
    testo TEXT NOT NULL,
    timestamp_ricezione TIMESTAMP NOT NULL DEFAULT now(),
    stato TEXT NOT NULL DEFAULT 'aperto',
    risposta_testo TEXT,
    timestamp_risposta TIMESTAMP
);
