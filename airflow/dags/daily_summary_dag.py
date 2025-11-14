from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import time

default_args = {
    'owner':'airflow',
    'depends_on_past': False,
    'start_date': datetime(2025,1,1),
    'retries': 1,
    'retry_delay': timedelta(minutes=5)
}

def generate_daily_summary(**context):
    try:
        from pymongo import MongoClient
        
        # Wait a bit for MongoDB to be ready
        max_retries = 5
        for i in range(max_retries):
            try:
                client = MongoClient('mongodb://mongo:27017/', serverSelectionTimeoutMS=5000)
                client.admin.command('ping')  # Test connection
                break
            except Exception as e:
                if i == max_retries - 1:
                    raise e
                time.sleep(10)
        
        db = client.ecomm
        
        # Calculate today's date
        today = datetime.utcnow().date()
        start = datetime(today.year, today.month, today.day)
        
        # Count total events today
        events_count = db.events.count_documents({'_ts': {'$gte': start}})
        
        # Get top products for today
        pipeline = [
            {'$match': {'_ts': {'$gte': start}}},
            {'$group': {'_id': '$product_id', 'views': {'$sum': 1}}},
            {'$sort': {'views': -1}},
            {'$limit': 10}
        ]
        top = list(db.events.aggregate(pipeline))
        
        report = {
            'date': start,
            'events_count': events_count,
            'top_products': top,
            'generated_at': datetime.utcnow()
        }
        
        # Insert or update today's report
        db.daily_reports.replace_one(
            {'date': start},
            report,
            upsert=True
        )
        
        print(f"Generated daily summary: {events_count} events, {len(top)} top products")
        return report
        
    except Exception as e:
        print(f"Error generating daily summary: {e}")
        raise

with DAG(
    'daily_summary', 
    default_args=default_args, 
    schedule_interval='@daily', 
    catchup=False,
    description='Daily e-commerce analytics summary'
) as dag:
    
    generate_summary_task = PythonOperator(
        task_id='generate_daily_summary',
        python_callable=generate_daily_summary
    )
