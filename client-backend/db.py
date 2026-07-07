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


def crea_ticket(id_ticket, id_utente, testo):
    """Inserisce un nuovo ticket con stato 'aperto'."""
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tickets (id, id_utente, testo, stato)
            VALUES (%s, %s, %s, 'aperto')
            """,
            (id_ticket, id_utente, testo),
        )
    conn.close()


def lista_ticket(id_utente):
    """Restituisce tutti i ticket di un utente."""
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, testo, stato, timestamp_creazione, risposta_testo, timestamp_risposta
            FROM tickets WHERE id_utente = %s ORDER BY timestamp_creazione DESC
            """,
            (id_utente,),
        )
        rows = cur.fetchall()
    conn.close()
    colonne = ["id", "testo", "stato", "timestamp_creazione", "risposta_testo", "timestamp_risposta"]
    return [dict(zip(colonne, r)) for r in rows]


def aggiorna_risposta(id_ticket, risposta_testo, stato):
    """Aggiorna un ticket con la risposta ricevuta dall'admin."""
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE tickets
            SET risposta_testo = %s, stato = %s, timestamp_risposta = now()
            WHERE id = %s
            """,
            (risposta_testo, stato, id_ticket),
        )
    conn.close()
