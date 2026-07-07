import json

import pika
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
import rabbit

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Risposta(BaseModel):
    testo: str


@app.get("/tickets")
def lista_ticket():
    return db.lista_ticket()


@app.post("/tickets/{id_ticket}/rispondi")
def rispondi_ticket(id_ticket: str, dati: Risposta):
    # 1. Salvo la risposta nel DB dell'admin e chiudo il ticket
    db.rispondi_ticket(id_ticket, dati.testo)

    # 2. Pubblico su RabbitMQ solo i campi di interesse per il client
    messaggio = {"id": id_ticket, "testo": dati.testo, "stato": "chiuso"}
    connection, channel = rabbit.get_channel()
    channel.basic_publish(
        exchange=rabbit.EXCHANGE,
        routing_key=rabbit.ROUTING_KEY_RESPONSE,
        body=json.dumps(messaggio),
        properties=pika.BasicProperties(delivery_mode=2),
    )
    connection.close()

    return {"id": id_ticket, "stato": "chiuso"}
