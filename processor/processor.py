import os, json, time
from confluent_kafka import Consumer
from pymongo import MongoClient
from collections import Counter
from datetime import datetime

KAFKA_BOOTSTRAP = os.environ.get('KAFKA_BOOTSTRAP_SERVERS','localhost:9092')
MONGO_URI = os.environ.get('MONGO_URI','mongodb://localhost:27017/ecomm')

client = MongoClient(MONGO_URI)
db = client.get_database()

c = Consumer({
    'bootstrap.servers': KAFKA_BOOTSTRAP,
    'group.id': 'processor-group',
    'auto.offset.reset': 'earliest'
})
topic = 'events'
c.subscribe([topic])

product_counter = Counter()
last_flush = time.time()

def flush_aggregates():
    top = product_counter.most_common(20)
    agg_doc = {
        'top_products': [{'product_id': pid, 'count': cnt} for pid, cnt in top],
        '_ts': datetime.utcnow(),
        '_updated': int(time.time())
    }
    db.aggregates.replace_one({'_id': 'top_products'}, {**agg_doc, '_id':'top_products'}, upsert=True)

try:
    while True:
        msg = c.poll(1.0)
        if msg is None:
            # periodic flush
            if time.time() - last_flush > 5:
                flush_aggregates()
            continue
        if msg.error():
            print("Consumer error:", msg.error())
            continue
        data = json.loads(msg.value().decode('utf-8'))
        data['_ts'] = datetime.utcnow()
        db.events.insert_one(data)
        if data.get('type') in ('view','purchase'):
            pid = data.get('product_id')
            if pid:
                product_counter[pid] += 1
        if time.time() - last_flush > 5:
            flush_aggregates()
            last_flush = time.time()
except KeyboardInterrupt:
    pass
finally:
    c.close()
