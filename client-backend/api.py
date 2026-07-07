import uuid
import json

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
import rabbit

app = FastAPI()

# Permette al frontend (servito da un'altra origine/porta) di chiamare questa API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class NuovoTicket(BaseModel):
    id_utente: str
    testo: str


@app.post("/tickets")
def crea_ticket(dati: NuovoTicket):
    id_ticket = str(uuid.uuid4())

    # 1. Salvo il ticket nel DB del client, con tutti i campi
    db.crea_ticket(id_ticket, dati.id_utente, dati.testo)

    # 2. Pubblico su RabbitMQ solo i campi di interesse per l'admin
    messaggio = {"id": id_ticket, "testo": dati.testo, "stato": "aperto"}
    connection, channel = rabbit.get_channel()
    channel.basic_publish(
        exchange=rabbit.EXCHANGE,
        routing_key=rabbit.ROUTING_KEY_NEW_TICKET,
        body=json.dumps(messaggio),
        properties=pika_properties(),
    )
    connection.close()

    return {"id": id_ticket, "stato": "aperto"}


@app.get("/tickets/{id_utente}")
def lista_ticket(id_utente: str):
    return db.lista_ticket(id_utente)


def pika_properties():
    import pika
    return pika.BasicProperties(delivery_mode=2)  # rende il messaggio persistente
