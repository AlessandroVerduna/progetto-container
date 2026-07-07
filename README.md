# Sistema di ticket support - architettura a microservizi

## Architettura

- **frontend-client** (Nginx, porta 8080): pagina dove i clienti aprono ticket
- **client-backend**: FastAPI + listener RabbitMQ, connesso a `postgres-client`
- **frontend-admin** (Nginx, porta 9090): dashboard dove l'admin risponde ai ticket
- **admin-backend**: FastAPI + listener RabbitMQ, connesso a `postgres-admin`
- **rabbitmq**: broker di messaggistica tra i due backend
- **postgres-client** / **postgres-admin**: due database Postgres separati

Client e admin **non comunicano mai direttamente**: ogni backend scrive solo
sul proprio database, e si scambiano le informazioni in modo asincrono
tramite RabbitMQ (consistenza eventuale).

## Flusso dei dati

1. Il cliente apre un ticket dal frontend (8080) → `client-backend` lo salva
   nel suo DB con un UUID generato al momento, poi pubblica su
   `tickets_exchange` (routing key `ticket.created`) solo i campi
   `id`, `testo`, `stato`.
2. Il listener di `admin-backend` riceve il messaggio e salva il ticket nel
   proprio DB.
3. L'admin risponde dal frontend (9090) → `admin-backend` aggiorna il suo DB
   (`stato: chiuso`) e pubblica su `tickets_exchange` (routing key
   `ticket.responded`) i campi `id`, `testo`, `stato`.
4. Il listener di `client-backend` riceve il messaggio e aggiorna il DB del
   cliente con la risposta.

## Avvio

1. Copia il file di esempio delle variabili d'ambiente:
   ```bash
   cp .env.example .env
   ```
   (poi modifica le password dentro `.env` se vuoi — non va mai versionato su Git)

2. Avvia tutto:
   ```bash
   docker compose up --build
   ```

- Frontend cliente: http://localhost:8080
- Frontend admin: http://localhost:9090

## Come osservare la consistenza eventuale

1. Apri un ticket dal frontend cliente (8080).
2. Vai subito sul frontend admin (9090) e aggiorna la lista: il ticket
   comparirà solo dopo che il messaggio è stato consumato dal listener
   (di solito quasi istantaneo, ma è un processo asincrono, non una
   chiamata diretta).
3. Rispondi al ticket dal frontend admin.
4. Torna sul frontend cliente e aggiorna la lista dei tuoi ticket: la
   risposta comparirà quando il listener del client avrà consumato il
   messaggio dalla coda.

Puoi anche controllare i due database direttamente per vedere che
contengono campi diversi per lo stesso ticket:

```bash
docker exec -it postgres-client psql -U client_user -d client_db -c "SELECT * FROM tickets;"
docker exec -it postgres-admin psql -U admin_user -d admin_db -c "SELECT * FROM tickets;"
```

## Note

- `wait -n` nello script di avvio dei backend richiede `bash` (presente
  nell'immagine `python:3.12-slim`).
- Se un processo (API o listener) va in crash, il container si ferma e
  Docker lo riavvia grazie a `restart: on-failure`.
- Testa sempre in locale prima della consegna: il comportamento reale di
  Docker (timing di avvio, rete, ecc.) va verificato sul tuo ambiente.
