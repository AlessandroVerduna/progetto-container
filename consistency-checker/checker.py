import os
import time
import psycopg2

# Ogni quanti secondi eseguire un controllo
CHECK_INTERVAL_SECONDS = int(os.environ.get("CHECK_INTERVAL_SECONDS", "60"))

# Dopo quanti controlli consecutivi falliti su uno stesso ticket
# lo segnaliamo come inconsistenza reale (e non solo ritardo di propagazione)
MISMATCH_THRESHOLD = int(os.environ.get("MISMATCH_THRESHOLD", "3"))

# Campi in comune tra i due DB, usati per il confronto
CAMPI_CONFRONTO = ["testo", "stato", "risposta_testo"]


def get_connection(host, dbname, user, password):
    """Prova a connettersi al DB, riprovando finché non è pronto."""
    while True:
        try:
            return psycopg2.connect(host=host, dbname=dbname, user=user, password=password)
        except psycopg2.OperationalError:
            print(f"DB {dbname} non pronto, riprovo tra 2 secondi...")
            time.sleep(2)


def leggi_ticket(host, dbname, user, password):
    """Legge tutti i ticket di un DB, restituendo un dizionario {id: {campi}}."""
    conn = get_connection(host, dbname, user, password)
    with conn, conn.cursor() as cur:
        cur.execute("SELECT id, testo, stato, risposta_testo FROM tickets")
        rows = cur.fetchall()
    conn.close()
    return {
        str(id_ticket): {"testo": testo, "stato": stato, "risposta_testo": risposta_testo}
        for id_ticket, testo, stato, risposta_testo in rows
    }


def confronta(client_tickets, admin_tickets):
    """Confronta i ticket dei due DB e restituisce la lista dei problemi trovati.

    Ogni problema è una tupla (id_ticket, descrizione).
    """
    problemi = []
    tutti_gli_id = set(client_tickets) | set(admin_tickets)

    for id_ticket in tutti_gli_id:
        in_client = id_ticket in client_tickets
        in_admin = id_ticket in admin_tickets

        if in_client and not in_admin:
            problemi.append((id_ticket, "presente solo su client_db"))
        elif in_admin and not in_client:
            problemi.append((id_ticket, "presente solo su admin_db"))
        else:
            campi_diversi = [
                campo for campo in CAMPI_CONFRONTO
                if client_tickets[id_ticket][campo] != admin_tickets[id_ticket][campo]
            ]
            if campi_diversi:
                problemi.append((id_ticket, f"campi diversi: {', '.join(campi_diversi)}"))

    return problemi, len(tutti_gli_id)


def main():
    # Contatore dei controlli consecutivi falliti, per ogni id_ticket problematico.
    # Si azzera appena il ticket torna consistente.
    contatori_falliti = {}

    print(
        f"Consistency-checker avviato "
        f"(intervallo: {CHECK_INTERVAL_SECONDS}s, soglia: {MISMATCH_THRESHOLD} controlli)"
    )

    while True:
        client_tickets = leggi_ticket(
            os.environ["CLIENT_DB_HOST"],
            os.environ["CLIENT_DB_NAME"],
            os.environ["CLIENT_DB_USER"],
            os.environ["CLIENT_DB_PASSWORD"],
        )
        admin_tickets = leggi_ticket(
            os.environ["ADMIN_DB_HOST"],
            os.environ["ADMIN_DB_NAME"],
            os.environ["ADMIN_DB_USER"],
            os.environ["ADMIN_DB_PASSWORD"],
        )

        problemi, totale_ticket = confronta(client_tickets, admin_tickets)
        id_con_problemi = {id_ticket for id_ticket, _ in problemi}

        # Aggiorno i contatori: incremento chi ha ancora un problema, azzero gli altri
        for id_ticket in id_con_problemi:
            contatori_falliti[id_ticket] = contatori_falliti.get(id_ticket, 0) + 1
        for id_ticket in list(contatori_falliti):
            if id_ticket not in id_con_problemi:
                del contatori_falliti[id_ticket]

        # Separo i problemi "in transito" (sotto soglia) da quelli reali (sopra soglia)
        reali = [
            (id_ticket, descrizione) for id_ticket, descrizione in problemi
            if contatori_falliti[id_ticket] >= MISMATCH_THRESHOLD
        ]
        in_transito = [
            (id_ticket, descrizione) for id_ticket, descrizione in problemi
            if contatori_falliti[id_ticket] < MISMATCH_THRESHOLD
        ]

        consistenti = totale_ticket - len(problemi)
        print(
            f"[Controllo] Totale: {totale_ticket} | "
            f"Consistenti: {consistenti} | "
            f"In transito: {len(in_transito)} | "
            f"INCONSISTENTI: {len(reali)}"
        )

        for id_ticket, descrizione in in_transito:
            print(f"  (in transito, {contatori_falliti[id_ticket]}/{MISMATCH_THRESHOLD}) {id_ticket}: {descrizione}")

        for id_ticket, descrizione in reali:
            print(f"  !!! INCONSISTENZA CONFERMATA !!! {id_ticket}: {descrizione}")

        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
