import os
import time
import psycopg2

DB_HOST = os.environ["DB_HOST"]
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]


def get_connection():
    """Prova a connettersi al DB, riprovando finché non è pronto."""
    while True:
        try:
            conn = psycopg2.connect(
                host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
            )
            return conn
        except psycopg2.OperationalError:
            print("DB non pronto, riprovo tra 2 secondi...")
            time.sleep(2)


def salva_nuovo_ticket(id_ticket, testo, stato):
    """Inserisce un ticket ricevuto dal client (chiamato dal listener)."""
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tickets (id, testo, stato)
            VALUES (%s, %s, %s)
            """,
            (id_ticket, testo, stato),
        )
    conn.close()


def lista_ticket():
    """Restituisce tutti i ticket (per la dashboard admin)."""
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, testo, stato, timestamp_ricezione, risposta_testo, timestamp_risposta
            FROM tickets ORDER BY timestamp_ricezione DESC
            """
        )
        rows = cur.fetchall()
    conn.close()
    colonne = ["id", "testo", "stato", "timestamp_ricezione", "risposta_testo", "timestamp_risposta"]
    return [dict(zip(colonne, r)) for r in rows]


def rispondi_ticket(id_ticket, risposta_testo):
    """Salva la risposta dell'admin e chiude il ticket."""
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE tickets
            SET risposta_testo = %s, stato = 'chiuso', timestamp_risposta = now()
            WHERE id = %s
            """,
            (risposta_testo, id_ticket),
        )
    conn.close()
