import json

import db
import rabbit


def on_message(channel, method, properties, body):
    messaggio = json.loads(body)
    print(f"Ricevuto nuovo ticket {messaggio['id']}")

    db.salva_nuovo_ticket(
        id_ticket=messaggio["id"],
        testo=messaggio["testo"],
        stato=messaggio["stato"],
    )

    channel.basic_ack(delivery_tag=method.delivery_tag)


def main():
    connection, channel = rabbit.get_channel()
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(
        queue=rabbit.QUEUE_NEW_TICKET, on_message_callback=on_message
    )
    print("In ascolto sulla coda dei nuovi ticket...")
    channel.start_consuming()


if __name__ == "__main__":
    main()
