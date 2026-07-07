import json

import db
import rabbit


def on_message(channel, method, properties, body):
    messaggio = json.loads(body)
    print(f"Ricevuta risposta per ticket {messaggio['id']}")

    db.aggiorna_risposta(
        id_ticket=messaggio["id"],
        risposta_testo=messaggio["testo"],
        stato=messaggio["stato"],
    )

    channel.basic_ack(delivery_tag=method.delivery_tag)


def main():
    connection, channel = rabbit.get_channel()
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(
        queue=rabbit.QUEUE_TICKET_RESPONSE, on_message_callback=on_message
    )
    print("In ascolto sulla coda delle risposte...")
    channel.start_consuming()


if __name__ == "__main__":
    main()
