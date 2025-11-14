# E-commerce Real-time Analytics - Setup Guide

## Prerequisites

- **Docker**: Version 20.10+ with Docker Compose
- **Git**: For cloning the repository
- **Web Browser**: For accessing dashboards
- **4GB+ RAM**: Recommended for running all services

## Quick Setup

### 1. Clone and Navigate
```bash
git clone <repository-url>
cd ecomm-realtime-analytics
```

### 2. Start All Services
```bash
# Make the build script executable
chmod +x build_and_run.sh

# Start all services
./build_and_run.sh
```

Or manually:
```bash
docker compose up --build
```

### 3. Wait for Services to Initialize
The startup process takes 2-3 minutes. Services will be ready when you see:
- Kafka: "Started NetworkTrafficServerConnector"
- MongoDB: "Waiting for connections"
- Backend: "Running on all addresses"
- Producer: "Starting producer. Generating events every 0.5s"

## Service Access Points

| Service | URL | Purpose |
|---------|-----|---------|
| **Dashboard** | http://localhost:5000 | Main analytics dashboard |
| **Airflow** | http://localhost:8080 | Workflow management (admin/admin) |
| **MongoDB** | localhost:27017 | Database direct access |
| **Kafka** | localhost:9092 | Message broker |

## Verification Steps

### 1. Check Dashboard
- Open http://localhost:5000
- You should see:
  - Top Products chart (initially empty)
  - Recent Events section
  - Real-time updates as events are generated

### 2. Verify Event Generation
```bash
# Check producer logs
docker compose logs producer

# Should show: "Starting producer. Generating events every 0.5s."
```

### 3. Check Data Processing
```bash
# Monitor processor logs
docker compose logs processor

# Verify MongoDB has data
docker exec -it $(docker compose ps -q mongo) mongosh ecomm --eval "db.events.countDocuments()"
```

### 4. Test API Endpoints
```bash
# Get top products
curl http://localhost:5000/api/top-products

# Get recent events
curl http://localhost:5000/api/raw-events
```

## Architecture Overview

```
Producer → Kafka → Processor → MongoDB → Backend → Frontend
                     ↓
                  Airflow (Daily Summary)
```

### Data Flow
1. **Producer**: Generates synthetic e-commerce events (views, cart additions, purchases)
2. **Kafka**: Streams events via `events` topic
3. **Processor**: Consumes events, stores raw data and creates aggregations
4. **MongoDB**: Stores events and aggregated data
5. **Backend**: Flask API + WebSocket for real-time updates
6. **Frontend**: Real-time dashboard with charts
7. **Airflow**: Daily batch processing for summaries

## Troubleshooting

### Common Issues

**1. Kafka Connection Errors**
```bash
# Check if Kafka is running
docker compose ps kafka

# Restart Kafka services
docker compose restart zookeeper kafka
```

**2. MongoDB Connection Issues**
```bash
# Verify MongoDB is accessible
docker exec -it $(docker compose ps -q mongo) mongosh --eval "db.runCommand('ping')"
```

**3. Port Conflicts**
If ports 5000, 8080, 9092, or 27017 are in use:
```bash
# Find processes using ports
lsof -i :5000
lsof -i :8080

# Kill conflicting processes or modify docker-compose.yml ports
```

**4. Service Dependencies**
```bash
# View service startup order
docker compose logs --timestamps | grep "started\|ready"

# Restart in dependency order
docker compose down
docker compose up zookeeper kafka mongo
# Wait 30 seconds, then:
docker compose up backend processor producer airflow
```

### Logs and Debugging

```bash
# View all service logs
docker compose logs

# Follow specific service logs
docker compose logs -f producer
docker compose logs -f processor
docker compose logs -f backend

# Check container status
docker compose ps
```

## Development Setup

### Running Individual Components

**Producer (Local Development)**
```bash
cd producer
pip install -r requirements.txt
KAFKA_BOOTSTRAP_SERVERS=localhost:9092 python producer.py
```

**Processor (Local Development)**
```bash
cd processor
pip install -r requirements.txt
KAFKA_BOOTSTRAP_SERVERS=localhost:9092 MONGO_URI=mongodb://localhost:27017/ecomm python processor.py
```

**Backend (Local Development)**
```bash
cd backend
pip install -r requirements.txt
MONGO_URI=mongodb://localhost:27017/ecomm python app.py
```

### Environment Variables

Create `.env` file for custom configuration:
```bash
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
MONGO_URI=mongodb://localhost:27017/ecomm
FLASK_DEBUG=1
```

## Data Schema

### Events Collection
```json
{
  "user_id": "user_42",
  "product_id": "prod_15",
  "type": "view|add_to_cart|purchase",
  "meta": {"source": "web"},
  "ts": 1704067200.123,
  "_ts": "2024-01-01T00:00:00Z"
}
```

### Aggregates Collection
```json
{
  "_id": "top_products",
  "top_products": [
    {"product_id": "prod_1", "count": 150},
    {"product_id": "prod_2", "count": 120}
  ],
  "_ts": "2024-01-01T00:00:00Z",
  "_updated": 1704067200
}
```

## Performance Notes

- **Producer Rate**: 2 events/second (configurable in [`producer.py`](producer/producer.py))
- **Processor Flush**: Every 5 seconds for aggregations
- **Frontend Updates**: Real-time via WebSocket
- **Memory Usage**: ~2GB for all services combined

## Shutdown

```bash
# Graceful shutdown
docker compose down

# Remove volumes (deletes all data)
docker compose down -v

# Remove images
docker compose down --rmi all
```

## Next Steps

1. **Scale Testing**: Increase producer rate in [`producer.py`](producer/producer.py)
2. **Add Metrics**: Integrate Prometheus/Grafana
3. **Data Retention**: Configure MongoDB TTL indexes
4. **Security**: Add authentication and SSL
5. **Monitoring**: Set up health checks and alerts

For more details, see the [README.md](README.md).