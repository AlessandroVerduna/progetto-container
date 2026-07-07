import os
import time
import pika

RABBITMQ_HOST = os.environ["RABBITMQ_HOST"]

EXCHANGE = "tickets_exchange"
QUEUE_NEW_TICKET = "new_ticket_queue"
QUEUE_TICKET_RESPONSE = "ticket_response_queue"
ROUTING_KEY_NEW_TICKET = "ticket.created"
ROUTING_KEY_RESPONSE = "ticket.responded"


def get_channel():
    """Si connette a RabbitMQ (con retry) e dichiara exchange + code.

    Sia il publisher che il consumer chiamano questa funzione: così, a
    prescindere da chi parte per primo, l'exchange e le code esistono
    sempre prima di essere usati.
    """
    while True:
        try:
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=RABBITMQ_HOST)
            )
            break
        except pika.exceptions.AMQPConnectionError:
            print("RabbitMQ non pronto, riprovo tra 2 secondi...")
            time.sleep(2)

    channel = connection.channel()
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)

    channel.queue_declare(queue=QUEUE_NEW_TICKET, durable=True)
    channel.queue_bind(
        exchange=EXCHANGE, queue=QUEUE_NEW_TICKET, routing_key=ROUTING_KEY_NEW_TICKET
    )

    channel.queue_declare(queue=QUEUE_TICKET_RESPONSE, durable=True)
    channel.queue_bind(
        exchange=EXCHANGE,
        queue=QUEUE_TICKET_RESPONSE,
        routing_key=ROUTING_KEY_RESPONSE,
    )

    return connection, channel
