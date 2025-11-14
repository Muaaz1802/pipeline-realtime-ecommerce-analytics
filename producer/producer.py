import os, json, random, time
from confluent_kafka import Producer

KAFKA_BOOTSTRAP = os.environ.get('KAFKA_BOOTSTRAP_SERVERS','localhost:9092')
p = Producer({'bootstrap.servers': KAFKA_BOOTSTRAP})
topic = 'events'

users = [f'user_{i}' for i in range(1,101)]
products = [f'prod_{i}' for i in range(1,51)]

event_types = ['view','add_to_cart','purchase']

def send_event():
    user = random.choice(users)
    product = random.choice(products)
    etype = random.choices(event_types, weights=[70,20,10])[0]
    event = {
        'user_id': user,
        'product_id': product,
        'type': etype,
        'meta': {'source':'web'},
        'ts': time.time()
    }
    p.produce(topic, json.dumps(event).encode('utf-8'))
    p.flush()

if __name__ == '__main__':
    print("Starting producer. Generating events every 0.5s.")
    try:
        while True:
            send_event()
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
