#!/bin/bash
set -e

# Avvio entrambi i processi in background
python listener.py &
uvicorn api:app --host 0.0.0.0 --port 8000 &

# Aspetto che UNO dei due termini (in condizioni normali non succede mai)
wait -n

# Se uno dei due muore, esco con errore: il container si ferma
# (con "restart: on-failure" nel docker-compose, si riavvia da solo)
exit $?
