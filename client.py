#!/usr/bin/env python3
"""
Python client for testing the SSE-based real-time messaging system.

This client demonstrates:
1. How to connect to an SSE endpoint
2. How to receive real-time messages
3. How to send messages to the server
"""

import json
import time
import uuid
import requests
from sseclient import SSEClient
from threading import Thread
import argparse

def receive_messages(server_url, client_name):
    """
    Connect to the SSE endpoint and receive messages.
    
    Server-Sent Events (SSE) Client Concept:
    - Client makes a GET request to the SSE endpoint
    - Server keeps the connection open
    - Server sends messages in a specific format (data: <message>\n\n)
    - Client receives messages in real-time as they are sent
    """
    # Construct the SSE endpoint URL
    sse_url = f"{server_url}/events"
    
    print(f"[{client_name}] Connecting to SSE endpoint: {sse_url}")
    
    try:
        # Create a streaming request to get the raw bytes response
        response = requests.get(sse_url, stream=True, headers={'Accept': 'text/event-stream'})
        
        # Create SSE client with the raw response
        messages = SSEClient(response)
        
        print(f"[{client_name}] Connected successfully!")
        print(f"[{client_name}] Waiting for messages...")
        
        # Listen for messages
        for msg in messages.events():
            if msg.data:
                try:
                    # Parse the JSON data
                    data = json.loads(msg.data)
                    handle_message(data, client_name)
                except json.JSONDecodeError:
                    print(f"[{client_name}] Received raw message: {msg.data}")
                    
    except KeyboardInterrupt:
        print(f"\n[{client_name}] Disconnecting...")
    except Exception as e:
        print(f"[{client_name}] Error: {e}")
    finally:
        print(f"[{client_name}] Disconnected.")

def handle_message(data, client_name):
    """
    Handle different types of messages received from the server.
    """
    msg_type = data.get('type', 'unknown')
    
    if msg_type == 'connected':
        client_id = data.get('clientId', 'unknown')
        print(f"[{client_name}] Connected with client ID: {client_id}")
    elif msg_type == 'heartbeat':
        # Heartbeat message to keep connection alive
        pass  # We can ignore these in the client
    elif msg_type == 'message':
        # Regular message
        sender = data.get('sender', 'anonymous')
        message = data.get('message', '')
        timestamp = data.get('timestamp', time.time())
        
        # Format timestamp
        time_str = time.strftime('%H:%M:%S', time.localtime(timestamp))
        
        print(f"[{client_name}] [{time_str}] {sender}: {message}")
    else:
        # Unknown message type
        print(f"[{client_name}] Received {msg_type}: {data}")

def send_message(server_url, sender_name, message):
    """
    Send a message to the server.
    """
    send_url = f"{server_url}/send"
    
    payload = {
        'sender': sender_name,
        'message': message
    }
    
    try:
        response = requests.post(
            send_url,
            json=payload,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('status') == 'success':
                print(f"Message sent successfully!")
            else:
                print(f"Error sending message: {result.get('message')}")
        else:
            print(f"Error sending message: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"Error sending message: {e}")

def main():
    parser = argparse.ArgumentParser(description='SSE Client for real-time messaging')
    parser.add_argument('--server', default='http://localhost:5000', 
                        help='Server URL (default: http://localhost:5000)')
    parser.add_argument('--name', default=f'client-{uuid.uuid4().hex[:8]}',
                        help='Client name for identification')
    parser.add_argument('--send', nargs=2, metavar=('SENDER', 'MESSAGE'),
                        help='Send a message: --send "sender_name" "message_text"')
    
    args = parser.parse_args()
    
    # If send option is provided, just send a message and exit
    if args.send:
        send_message(args.server, args.send[0], args.send[1])
        return
    
    # Otherwise, start receiving messages
    print(f"Starting SSE client: {args.name}")
    print(f"Server URL: {args.server}")
    print("Press Ctrl+C to disconnect")
    print("-" * 50)
    
    # Run the receiver in the main thread (no threading)
    receive_messages(args.server, args.name)

if __name__ == '__main__':
    main()