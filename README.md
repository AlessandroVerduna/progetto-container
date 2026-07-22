# Sistema di ticket support - architettura a microservizi

## Architettura

- **frontend-client** (Nginx, porta 8080): pagina dove i clienti aprono ticket
- **client-backend**: FastAPI + listener RabbitMQ, connesso a `postgres-client`
- **frontend-admin** (Nginx, porta 9090): dashboard dove l'admin risponde ai ticket
- **admin-backend**: FastAPI + listener RabbitMQ, connesso a `postgres-admin`
- **rabbitmq**: broker di messaggistica tra i due backend
- **postgres-client** / **postgres-admin**: due database Postgres separati
- **portainer**: dashboard web per monitorare tutti i container (porta 9000)
- **consistency-checker**: confronta periodicamente i due DB e segnala eventuali inconsistenze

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
- Portainer: http://localhost:9000

## Registry delle immagini (Docker Hub)

Le immagini dei 5 servizi custom (client-backend, admin-backend,
frontend-client, frontend-admin, consistency-checker) sono taggate su
Docker Hub sotto `mn025/<nome-servizio>:latest`.

Per pubblicare una nuova versione delle immagini:
```bash
docker login
docker compose build
docker compose push
```

Per chi vuole solo avviare il progetto senza buildare in locale
(es. un compagno di team):
```bash
docker compose pull
docker compose up
```

Se i repository su Docker Hub sono privati, serve prima un `docker login`
con un account autorizzato come collaboratore.

## Deploy su Kubernetes (k3s con Rancher Desktop)

In alternativa a `docker compose`, il progetto include manifest Kubernetes
nella cartella `k8s/`, pensati per girare su un cluster k3s locale fornito
da Rancher Desktop.

1. In Rancher Desktop vai su **Preferences → Kubernetes** e spunta
   **Enable Kubernetes** (usa k3s internamente). Aspetta che l'icona di
   stato diventi verde.

2. Rancher Desktop crea automaticamente un context kubeconfig chiamato
   `rancher-desktop`. Attivalo:
   ```bash
   kubectl config use-context rancher-desktop
   kubectl get nodes   # deve mostrare un nodo in stato Ready
   ```

3. Applica tutti i manifest (sono numerati per rispettare le dipendenze:
   secrets → configmap → database → rabbitmq → backend → frontend →
   consistency-checker):
   ```bash
   kubectl apply -f k8s/
   ```

4. Controlla che tutti i pod siano `Running`:
   ```bash
   kubectl get pods -w
   ```

- Frontend cliente: http://localhost:30080
- Frontend admin: http://localhost:30090

I Service dei due frontend sono di tipo `NodePort`, con `nodePort` fissato
rispettivamente a `30080` e `30090` (il range valido per i NodePort è
30000-32767): sono queste le porte da usare per accedervi da browser,
non il `port` interno al cluster (`8080`/`9090`).

Le credenziali dei database e altri segreti sono in `k8s/00-secrets.yaml`
in chiaro (`stringData`), solo per semplicità didattica: in un contesto
reale andrebbero gestiti diversamente (es. Sealed Secrets, Vault, ecc.).

Per rimuovere tutto:
```bash
kubectl delete -f k8s/
```

## Monitoraggio con Portainer

Al primo accesso a http://localhost:9000, Portainer ti chiede di creare un
utente amministratore (hai pochi minuti per farlo, altrimenti si blocca e
serve riavviare il container). Seleziona poi l'ambiente "local": vedrai
tutti i container del progetto (backend, frontend, database, RabbitMQ),
i loro log in tempo reale, l'uso di CPU/RAM e potrai riavviarli
singolarmente da interfaccia grafica.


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

## Consistency-checker

Un container dedicato confronta ogni 60 secondi i ticket presenti nei due
DB (campi `testo`, `stato`, `risposta_testo`) e stampa un report nei log:

```bash
docker compose logs -f consistency-checker
```

Un ticket appena creato non sarà subito presente sull'altro DB: è normale,
è la consistenza eventuale in azione. Per questo il checker non segnala
subito un problema, ma solo dopo `MISMATCH_THRESHOLD` controlli consecutivi
falliti sullo stesso ticket (default: 3, cioè ~3 minuti). Prima di allora lo
riporta come "in transito". Entrambe le soglie (`CHECK_INTERVAL_SECONDS` e
`MISMATCH_THRESHOLD`) sono variabili d'ambiente nel `docker-compose.yml`.

Nota: i contatori sono tenuti in memoria dal processo, quindi se il
container del checker si riavvia, si azzerano.


## Note

- `wait -n` nello script di avvio dei backend richiede `bash` (presente
  nell'immagine `python:3.12-slim`).
- Se un processo (API o listener) va in crash, il container si ferma e
  Docker lo riavvia grazie a `restart: on-failure`.
- Testa sempre in locale prima della consegna: il comportamento reale di
  Docker (timing di avvio, rete, ecc.) va verificato sul tuo ambiente.
