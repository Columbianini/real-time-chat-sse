# Real-time Messaging System with Redis + SSE

This project demonstrates a real-time messaging system built with Python, Redis, and Server-Sent Events (SSE).

## Features

- Real-time message broadcasting to all connected clients
- Client identification and session management
- Redis pub/sub pattern for scalable messaging
- Web interface for testing
- Command-line client for testing

## Prerequisites

- Python 3.8+
- Redis server
- Pixi (package manager)

## Installation

1. **Install Redis**:
   ```bash
   # On Ubuntu/Debian:
   sudo apt update
   sudo apt install redis-server
   
   # On macOS with Homebrew:
   brew install redis
   
   # Start Redis server:
   redis-server
   ```

2. **Install dependencies with Pixi**:
   ```bash
   pixi install
   ```

## Project Structure

```
├── server.py          # Flask server with SSE endpoints
├── client.py          # Python client for testing
├── templates/
│   └── index.html     # Web interface for testing
├── pixi.toml          # Pixi project configuration
└── README.md          # This file
```

## Running the System

1. **Start the server**:
   ```bash
   pixi run python server.py
   ```
   
   Or with Gunicorn (production):
   ```bash
   pixi run gunicorn -w 4 -b 0.0.0.0:5000 server:app
   ```

2. **Open the web interface**:
   Navigate to `http://localhost:5000` in your browser.

3. **Run the Python client**:
   ```bash
   pixi run python client.py --name client1
   ```

## How It Works

### Server-Sent Events (SSE)

SSE is a technology where a server can push updates to clients over a single HTTP connection:

1. Client connects to `/events` endpoint
2. Server keeps the connection open
3. Server sends messages in a specific format (`data: <message>\n\n`)
4. Client receives messages in real-time as they are sent
5. Connection stays open until client disconnects

### Redis Pub/Sub Pattern

Redis Pub/Sub enables broadcasting messages to multiple clients efficiently:

1. Publisher sends messages to a Redis channel
2. Subscribers listen for messages on Redis channels
3. Redis handles message distribution to all subscribers
4. This pattern allows for scalable real-time messaging

### Client Identification

Each client gets a unique ID for tracking and management:

1. Client connects to SSE endpoint
2. Server generates or retrieves client ID from session
3. Client information is stored in memory
4. Server can track and manage connected clients

## API Endpoints

- `GET /` - Serve the web interface
- `GET /events` - SSE endpoint for real-time updates
- `POST /send` - Send a message to all connected clients
- `GET /clients` - List all connected clients (debug)
- `GET /stats` - Show system statistics (debug)

## Testing

1. **Web Interface Testing**:
   - Open multiple browser windows to `http://localhost:5000`
   - Send messages from one window
   - See messages appear in real-time in all windows

2. **Command-line Client Testing**:
   ```bash
   # Terminal 1
   pixi run python client.py --name client1
   
   # Terminal 2
   pixi run python client.py --name client2
   
   # Terminal 3 - Send a message
   pixi run python client.py --send "sender1" "Hello, world!"
   ```

## Code Explanation

### server.py

The server implements:

1. **SSE Endpoint (`/events`)**:
   - Generates unique client IDs
   - Maintains client connections
   - Sends messages in SSE format
   - Handles connection cleanup

2. **Message Publishing (`/send`)**:
   - Receives messages from clients
   - Publishes to Redis channel
   - Adds metadata (timestamps, sender info)

3. **Redis Integration**:
   - Redis listener subscribes to message channel
   - Broadcasts messages to all connected clients
   - Handles connection failures gracefully

### client.py

The client demonstrates:

1. **SSE Connection**:
   - Connects to server's SSE endpoint
   - Receives real-time messages
   - Handles different message types

2. **Message Sending**:
   - Sends messages to server via HTTP POST
   - Handles server responses

### templates/index.html

The web interface provides:

1. **Real-time Message Display**:
   - Shows messages as they arrive
   - Different styling for own messages vs others
   - Automatic scrolling to newest messages

2. **Message Input**:
   - Text input for sending messages
   - Send button and Enter key support
   - Connection management controls

## Troubleshooting

1. **Redis Connection Issues**:
   - Ensure Redis server is running (`redis-server`)
   - Check Redis is listening on localhost:6379

2. **SSE Connection Issues**:
   - Check browser developer tools Network tab
   - Ensure server is running on correct port
   - Verify CORS settings if needed

3. **Messages Not Broadcasting**:
   - Check Redis pub/sub is working correctly
   - Verify client connections are established
   - Check server logs for errors

## Extending the System

Possible enhancements:

1. **Authentication**:
   - Add user login system
   - Associate messages with user accounts

2. **Message Persistence**:
   - Store messages in database
   - Load message history on connection

3. **Private Messaging**:
   - Add direct message functionality
   - Implement message routing

4. **Scalability**:
   - Use Redis for client session storage
   - Implement load balancing
   - Add message queuing for high volume