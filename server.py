import json
import uuid
import redis
import time
import threading
from flask import Flask, render_template, request, Response, session, jsonify
from flask_assets import Environment
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

# Initialize Flask-Assets
assets = Environment(app)

# Redis connection
# Connect to Redis server (default: localhost:6379)
redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# In-memory storage for connected clients (in production, you might want to use Redis for this too)
connected_clients = {}

# SSE message queue (using Redis pub/sub)
MESSAGES_CHANNEL = 'messages'

def redis_listener():
    """
    Redis listener thread that subscribes to the messages channel
    and broadcasts messages to all connected SSE clients.
    
    Redis Pub/Sub Pattern:
    - Publisher: Sends messages to a Redis channel
    - Subscriber: Listens for messages on a Redis channel
    - This pattern allows for broadcasting messages to multiple clients efficiently
    """
    pubsub = redis_client.pubsub()
    pubsub.subscribe(MESSAGES_CHANNEL)
    
    logger.info("Redis listener started, subscribed to channel: %s", MESSAGES_CHANNEL)
    
    for message in pubsub.listen():
        if message['type'] == 'message':
            # Get the data from Redis message
            data = message['data']
            logger.info("Received message from Redis: %s", data)
            
            # Broadcast to all connected clients
            # In a real-world scenario, you might want to filter clients based on rooms/topics
            for client_id, client_info in list(connected_clients.items()):
                try:
                    # Send the message to the client's queue
                    client_info['queue'].put(data)
                except Exception as e:
                    logger.error("Error sending message to client %s: %s", client_id, str(e))
                    # Remove disconnected clients
                    if client_id in connected_clients:
                        del connected_clients[client_id]

# Start Redis listener in a separate thread
listener_thread = threading.Thread(target=redis_listener, daemon=True)
listener_thread.start()

@app.route('/')
def index():
    """
    Serve the main HTML page for testing the SSE connection.
    """
    return render_template('index.html')

@app.route('/events')
def events():
    """
    SSE endpoint for clients to connect and receive real-time updates.
    
    Server-Sent Events (SSE) Concept:
    - Server pushes updates to clients over a single HTTP connection
    - Connection stays open until client disconnects
    - Messages are sent in a specific text format with 'data:' prefix
    - Client automatically reconnects if connection is lost
    
    Client Identification:
    - Each client gets a unique ID either from session or generated
    - Client info is stored in connected_clients dictionary
    - This allows server to track and manage connected clients
    """
    # Generate or retrieve client ID
    client_id = session.get('client_id')
    if not client_id:
        client_id = str(uuid.uuid4())
        session['client_id'] = client_id
    
    # Create a queue for this client's messages
    import queue
    client_queue = queue.Queue()
    
    # Store client information
    connected_clients[client_id] = {
        'queue': client_queue,
        'connected_at': time.time(),
        'user_agent': request.headers.get('User-Agent', 'Unknown')
    }
    
    logger.info("Client connected: %s", client_id)
    
    def event_stream():
        """
        Generator function that yields SSE messages to the client.
        """
        try:
            # Send initial connection message
            yield f"data: {json.dumps({'type': 'connected', 'clientId': client_id})}\n\n".encode('utf-8')
            
            while True:
                try:
                    # Wait for a message from the queue (with timeout to allow graceful shutdown)
                    message = client_queue.get(timeout=30)
                    yield f"data: {message}\n\n".encode('utf-8')
                except queue.Empty:
                    # Send a heartbeat to keep connection alive
                    yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n".encode('utf-8')
                    
        except GeneratorExit:
            logger.info("Client disconnected: %s", client_id)
        except Exception as e:
            logger.error("Error in event stream for client %s: %s", client_id, str(e))
        finally:
            # Clean up when client disconnects
            if client_id in connected_clients:
                del connected_clients[client_id]
    
    # Return SSE response with proper headers
    return Response(event_stream(), mimetype="text/event-stream", 
                    headers={
                        'Cache-Control': 'no-cache',
                        'Connection': 'keep-alive',
                        'Access-Control-Allow-Origin': '*'
                    })

@app.route('/send', methods=['POST'])
def send_message():
    """
    Endpoint to send messages that will be broadcasted to all connected clients.
    
    This endpoint:
    1. Receives a message from a client
    2. Publishes it to Redis channel
    3. Redis listener broadcasts it to all connected SSE clients
    """
    try:
        # Get message data from request
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        # Add timestamp and metadata
        message_data = {
            'id': str(uuid.uuid4()),
            'timestamp': time.time(),
            'sender': data.get('sender', 'anonymous'),
            'message': data.get('message', ''),
            'type': 'message'
        }
        
        # Publish message to Redis channel
        # This is where Redis pub/sub pattern comes into play:
        # - Publisher sends message to a channel
        # - All subscribers receive the message
        redis_client.publish(MESSAGES_CHANNEL, json.dumps(message_data))
        
        logger.info("Message published to Redis: %s", message_data)
        
        return jsonify({'status': 'success', 'message': 'Message sent successfully'})
    except Exception as e:
        logger.error("Error sending message: %s", str(e))
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/clients')
def list_clients():
    """
    Debug endpoint to list all connected clients.
    """
    clients_info = []
    for client_id, client_info in connected_clients.items():
        clients_info.append({
            'id': client_id,
            'connected_at': client_info['connected_at'],
            'user_agent': client_info['user_agent']
        })
    
    return jsonify({
        'count': len(connected_clients),
        'clients': clients_info
    })

@app.route('/stats')
def stats():
    """
    Debug endpoint to show system statistics.
    """
    return jsonify({
        'connected_clients': len(connected_clients),
        'redis_ping': redis_client.ping(),
        'channel': MESSAGES_CHANNEL
    })

if __name__ == '__main__':
    # Run the Flask app
    # In production, use Gunicorn instead: gunicorn server:app
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)