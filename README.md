# E-Commerce Real-Time Analytics Workflow

## Overview

This document describes the complete data workflow implemented in the e-commerce real-time analytics system. The architecture follows a modern streaming data pipeline pattern with real-time processing, aggregation, and visualization capabilities.

## Architecture Diagram

```
┌─────────────┐    ┌─────────┐    ┌─────────────┐    ┌─────────────┐    ┌──────────────┐
│   Producer  │───▶│  Kafka  │───▶│  Processor  │───▶│   MongoDB   │───▶│   Backend    │
│ (Synthetic  │    │ Events  │    │ (Real-time  │    │ (Storage &  │    │ (Flask API)  │
│ E-commerce  │    │ Topic   │    │ Processing) │    │ Aggregates) │    │              │
│ Events)     │    │         │    │             │    │             │    │              │
└─────────────┘    └─────────┘    └─────────────┘    └─────────────┘    └──────────────┘
                                                              │                    │
                                                              ▼                    ▼
                                                    ┌─────────────┐    ┌──────────────┐
                                                    │   Airflow   │    │   Frontend   │
                                                    │  (Daily     │    │ (Dashboard & │
                                                    │ Summaries)  │    │ Visualize)   │
                                                    └─────────────┘    └──────────────┘
```

## Detailed Workflow

### 1. Data Generation Layer

**Component**: [`producer/producer.py`](producer/producer.py)

**Purpose**: Simulates real-world e-commerce user interactions

**Configuration**:
- **Frequency**: Generates events every 0.5 seconds
- **Users**: 100 simulated users (`user_1` to `user_100`)
- **Products**: 50 products (`prod_1` to `prod_50`)
- **Event Distribution**:
  - 70% - Product views
  - 20% - Add to cart actions
  - 10% - Purchase transactions

**Event Schema**:
```json
{
  "user_id": "user_42",
  "product_id": "prod_15",
  "type": "view|add_to_cart|purchase",
  "meta": {"source": "web"},
  "ts": 1704067200.123
}
```

**Output**: Events published to Kafka topic `events`

---

### 2. Message Streaming Layer

**Components**: 
- Zookeeper (Kafka coordination)
- Kafka Broker (Message streaming)

**Configuration**:
- **Topic**: `events`
- **Consumer Group**: `processor-group`
- **Retention**: Default Kafka retention policies
- **Partitioning**: Single partition for simplicity

**Purpose**: Provides reliable, scalable message delivery between producer and processor

---

### 3. Real-Time Processing Layer

**Component**: [`processor/processor.py`](processor/processor.py)

**Processing Logic**:

1. **Event Consumption**:
   - Consumes messages from Kafka `events` topic
   - Adds processing timestamp (`_ts`) to each event

2. **Data Storage**:
   - Stores raw events in MongoDB `events` collection
   - Maintains real-time processing history

3. **In-Memory Aggregation**:
   - Tracks product view/purchase counts in memory
   - Updates counters for each processed event

4. **Periodic Flushing**:
   - Every 5 seconds, saves aggregated data to MongoDB
   - Updates `aggregates` collection with top products

**Aggregation Document Structure**:
```json
{
  "_id": "top_products",
  "top_products": [
    {"product_id": "prod_1", "count": 150},
    {"product_id": "prod_2", "count": 120},
    {"product_id": "prod_3", "count": 95}
  ],
  "_ts": "2024-01-01T00:00:00Z",
  "_updated": 1704067200
}
```

---

### 4. Data Storage Layer

**Component**: MongoDB Database

**Database**: `ecomm`

**Collections**:

| Collection | Purpose | Document Structure |
|------------|---------|-------------------|
| `events` | Raw event storage | Original event + `_ts` timestamp |
| `aggregates` | Real-time metrics | Top products with counts |
| `daily_reports` | Historical summaries | Daily aggregated statistics |

**Indexes**: Optimized for time-series queries on `_ts` field

---

### 5. API Layer

**Component**: [`backend/app.py`](backend/app.py)

**Framework**: Flask web server

**Endpoints**:

| Endpoint | Method | Purpose | Response |
|----------|--------|---------|----------|
| `/` | GET | Dashboard UI | HTML page with real-time charts |
| `/api/top-products` | GET | Current top products | JSON array of products with counts |
| `/api/raw-events` | GET | Recent events | JSON array of latest 25 events |
| `/health` | GET | System status | Health check response |

**Data Flow**:
- Connects to MongoDB `ecomm` database
- Queries collections for latest data
- Serves both API endpoints and dashboard UI

---

### 6. Visualization Layer

**Component**: [`frontend/index.html`](frontend/index.html) + Backend Templates

**Technology Stack**:
- HTML5 + CSS3 for structure and styling
- Chart.js for interactive bar charts
- Vanilla JavaScript for real-time updates

**Dashboard Features**:

1. **Real-Time Metrics**:
   - Total events processed
   - Number of unique products
   - Current top product

2. **Interactive Charts**:
   - Bar chart of top products by activity
   - Dynamic updates every 3 seconds

3. **Live Events Feed**:
   - Recent events with type-specific emojis
   - Real-time scrolling feed of user actions

4. **Auto-Refresh**:
   - Polls backend APIs every 3 seconds
   - Smooth chart transitions and updates

---

### 7. Batch Processing Layer

**Component**: [`airflow/dags/daily_summary_dag.py`](airflow/dags/daily_summary_dag.py)

**Scheduler**: Apache Airflow

**DAG Configuration**:
- **Schedule**: Daily at midnight (`0 0 * * *`)
- **Start Date**: January 1, 2024
- **Catchup**: Disabled

**Processing Steps**:

1. **Data Aggregation**:
   ```python
   # Aggregates daily metrics from events collection
   pipeline = [
       {"$match": {"_ts": {"$gte": start_date, "$lt": end_date}}},
       {"$group": {"_id": "$type", "count": {"$sum": 1}}}
   ]
   ```

2. **Report Generation**:
   - Calculates daily event counts by type
   - Identifies top products for the day
   - Stores summary in `daily_reports` collection

3. **Historical Data**:
   - Enables trend analysis and reporting
   - Supports business intelligence queries

---

## Infrastructure Components

**Orchestration**: [`docker-compose.yml`](docker-compose.yml)

| Service | Image | Port(s) | Purpose |
|---------|-------|---------|---------|
| zookeeper | confluentinc/cp-zookeeper | 2181 | Kafka coordination |
| kafka | confluentinc/cp-kafka | 9092, 9093 | Message broker |
| mongo | mongo:latest | 27017 | Data persistence |
| producer | Custom build | - | Event generation |
| processor | Custom build | - | Stream processing |
| backend | Custom build | 5000 | API + Dashboard |
| airflow | apache/airflow | 8080 | Workflow management |

---

## Data Flow Timeline

### Real-Time Flow (Continuous)
```
0.0s  → Producer generates event
0.1s  → Event published to Kafka
0.2s  → Processor consumes event
0.3s  → Event stored in MongoDB
0.4s  → In-memory counters updated
...
5.0s  → Aggregates flushed to MongoDB
...
3.0s  → Frontend polls for updates
3.1s  → Charts and metrics refreshed
```

### Batch Flow (Daily)
```
00:00 → Airflow DAG triggered
00:01 → Connect to MongoDB
00:02 → Query previous day's events
00:03 → Generate daily summary
00:04 → Store in daily_reports collection
00:05 → DAG completion
```

---

## Access Points

| Service | URL | Credentials | Purpose |
|---------|-----|-------------|---------|
| Dashboard | http://localhost:5000 | - | Real-time analytics |
| Airflow UI | http://localhost:8080 | admin/admin | Workflow management |
| MongoDB | localhost:27017 | - | Direct database access |
| Kafka | localhost:9092 | - | Message broker access |

---

## Performance Characteristics

### Throughput
- **Producer**: 2 events/second
- **Processor**: Real-time consumption with 5-second aggregation
- **Frontend**: 3-second refresh rate

### Scalability
- **Horizontal**: Add more Kafka partitions and processor instances
- **Vertical**: Increase MongoDB and Kafka resources
- **Storage**: MongoDB collections with time-based indexing

### Reliability
- **Kafka**: Message persistence and replication
- **MongoDB**: Data durability and consistency
- **Airflow**: Retry policies and failure handling
- **Docker**: Container restart policies

---

## Monitoring and Observability

### Health Checks
- Backend `/health` endpoint
- Docker container health monitoring
- Kafka topic and consumer lag monitoring

### Logging
- Application logs from all services
- Kafka broker and Zookeeper logs
- MongoDB operation logs
- Airflow task execution logs

---

## Development and Deployment

### Local Development
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f [service-name]

# Stop services
docker-compose down
```

### Data Verification
```bash
# Check MongoDB data
docker exec -it mongo mongo ecomm
> db.events.count()
> db.aggregates.findOne()

# Check Kafka topics
docker exec -it kafka kafka-topics --list --bootstrap-server localhost:9092
```

