from flask import Flask, jsonify, render_template_string
from pymongo import MongoClient
import os
from datetime import datetime

app = Flask(__name__)

# MongoDB connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/ecomm')
client = MongoClient(MONGO_URI)
db = client.ecomm

# Dashboard HTML template
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>E-commerce Analytics Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { 
            font-family: Arial, sans-serif; 
            margin: 20px; 
            background-color: #f5f5f5;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .metrics { 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
            gap: 20px; 
            margin-bottom: 20px; 
        }
        .metric { 
            text-align: center; 
            padding: 20px; 
            background: white; 
            border-radius: 8px; 
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .metric h3 { margin: 0 0 10px 0; color: #333; }
        .metric .value { font-size: 2em; font-weight: bold; color: #667eea; }
        .dashboard { 
            display: grid; 
            grid-template-columns: 2fr 1fr; 
            gap: 20px; 
        }
        .card { 
            background: white;
            border-radius: 8px; 
            padding: 20px; 
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .card h2 { margin-top: 0; color: #333; }
        #recent-events { max-height: 400px; overflow-y: auto; }
        .event { 
            padding: 10px; 
            border-bottom: 1px solid #eee; 
            margin: 5px 0;
        }
        .event:last-child { border-bottom: none; }
        .event-type { font-weight: bold; }
        .event-time { color: #666; font-size: 0.9em; }
        .status { 
            display: inline-block; 
            padding: 4px 8px; 
            border-radius: 4px; 
            font-size: 0.8em; 
            margin-left: 10px;
        }
        .status.connected { background: #d4edda; color: #155724; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛒 E-commerce Real-time Analytics Dashboard</h1>
        <p>Live data streaming and analytics for your e-commerce platform</p>
    </div>
    
    <div class="metrics">
        <div class="metric">
            <h3>Total Events</h3>
            <div class="value" id="total-events">Loading...</div>
        </div>
        <div class="metric">
            <h3>Unique Products</h3>
            <div class="value" id="unique-products">Loading...</div>
        </div>
        <div class="metric">
            <h3>Top Product</h3>
            <div class="value" id="top-product">Loading...</div>
        </div>
        <div class="metric">
            <h3>Data Status</h3>
            <div class="value">
                <span class="status connected">Live</span>
            </div>
        </div>
    </div>

    <div class="dashboard">
        <div class="card">
            <h2>📊 Top Products (Real-time)</h2>
            <canvas id="topProductsChart" width="400" height="200"></canvas>
        </div>
        
        <div class="card">
            <h2>📋 Recent Events</h2>
            <div id="recent-events">Loading...</div>
        </div>
    </div>

    <script>
        let topProductsChart;
        
        // Initialize top products chart
        const ctx = document.getElementById('topProductsChart').getContext('2d');
        topProductsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: [],
                datasets: [{
                    label: 'Event Count',
                    data: [],
                    backgroundColor: [
                        'rgba(255, 99, 132, 0.8)',
                        'rgba(54, 162, 235, 0.8)',
                        'rgba(255, 205, 86, 0.8)',
                        'rgba(75, 192, 192, 0.8)',
                        'rgba(153, 102, 255, 0.8)',
                        'rgba(255, 159, 64, 0.8)',
                        'rgba(199, 199, 199, 0.8)',
                        'rgba(83, 102, 255, 0.8)',
                        'rgba(255, 99, 255, 0.8)',
                        'rgba(99, 255, 132, 0.8)'
                    ],
                    borderColor: [
                        'rgba(255, 99, 132, 1)',
                        'rgba(54, 162, 235, 1)',
                        'rgba(255, 205, 86, 1)',
                        'rgba(75, 192, 192, 1)',
                        'rgba(153, 102, 255, 1)',
                        'rgba(255, 159, 64, 1)',
                        'rgba(199, 199, 199, 1)',
                        'rgba(83, 102, 255, 1)',
                        'rgba(255, 99, 255, 1)',
                        'rgba(99, 255, 132, 1)'
                    ],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: { 
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });

        // Fetch and update data
        async function fetchData() {
            try {
                // Get top products
                const topResponse = await fetch('/api/top-products');
                const topProducts = await topResponse.json();
                
                if (Array.isArray(topProducts)) {
                    updateTopProductsChart(topProducts.slice(0, 10));
                    
                    // Update metrics
                    document.getElementById('unique-products').textContent = topProducts.length;
                    if (topProducts.length > 0) {
                        document.getElementById('top-product').textContent = topProducts[0].product_id;
                    }
                }

                // Get recent events
                const eventsResponse = await fetch('/api/raw-events');
                const eventsData = await eventsResponse.json();
                
                if (eventsData.success) {
                    updateRecentEvents(eventsData.data);
                    document.getElementById('total-events').textContent = eventsData.total.toLocaleString();
                }
            } catch (error) {
                console.error('Error fetching data:', error);
                document.getElementById('total-events').textContent = 'Error';
            }
        }

        function updateTopProductsChart(data) {
            const labels = data.map(item => item.product_id);
            const values = data.map(item => item.count);
            
            topProductsChart.data.labels = labels;
            topProductsChart.data.datasets[0].data = values;
            topProductsChart.update();
        }

        function updateRecentEvents(events) {
            const container = document.getElementById('recent-events');
            container.innerHTML = events.slice(0, 15).map(event => {
                const eventTime = new Date(event._ts || event.ts || Date.now());
                const typeEmoji = {
                    'view': '👁️',
                    'add_to_cart': '🛒',
                    'purchase': '💳'
                };
                
                return `
                    <div class="event">
                        <div class="event-type">
                            ${typeEmoji[event.type] || '📝'} ${event.type}
                        </div>
                        <div>Product: <strong>${event.product_id}</strong> | User: ${event.user_id}</div>
                        <div class="event-time">${eventTime.toLocaleString()}</div>
                    </div>
                `;
            }).join('');
        }

        // Initial data load
        fetchData();
        
        // Refresh data every 3 seconds
        setInterval(fetchData, 3000);
        
        // Add loading animation
        let dots = 0;
        setInterval(() => {
            const loadingElements = document.querySelectorAll('[id$="-events"]:contains("Loading")');
            loadingElements.forEach(el => {
                if (el.textContent.includes('Loading')) {
                    dots = (dots + 1) % 4;
                    el.textContent = 'Loading' + '.'.repeat(dots);
                }
            });
        }, 500);
    </script>
</body>
</html>
"""

@app.route('/')
def dashboard():
    """Main dashboard page"""
    return render_template_string(DASHBOARD_TEMPLATE)

@app.route('/api/top-products')
def top_products():
    """Get top products by views"""
    try:
        # Get aggregated data from MongoDB
        aggregates = db.aggregates.find_one({'_id': 'top_products'})
        
        if aggregates and 'top_products' in aggregates:
            return jsonify(aggregates['top_products'])
        else:
            return jsonify([])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/raw-events')
def raw_events():
    """Get recent raw events"""
    try:
        events = list(db.events.find().sort('_ts', -1).limit(25))
        total_events = db.events.count_documents({})
        
        # Convert ObjectId to string for JSON serialization
        for event in events:
            event['_id'] = str(event['_id'])
            if isinstance(event.get('_ts'), datetime):
                event['_ts'] = event['_ts'].isoformat()
        
        return jsonify({
            'success': True,
            'data': events,
            'total': total_events
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    try:
        # Test MongoDB connection
        db.admin.command('ping')
        return jsonify({
            'status': 'healthy',
            'mongodb': 'connected',
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("Starting E-commerce Analytics Backend...")
    print("Dashboard: http://localhost:5000")
    print("API: http://localhost:5000/api/top-products")
    app.run(host='0.0.0.0', port=5000, debug=True)