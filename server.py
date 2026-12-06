from socket import *
import threading
import json

# Fixed header size for messages.
HEADERSIZE = 64
serverPort = 19000

# Keep a dictionary for all connected client sockets and protect it.
clients = {}
clients_lock = threading.Lock()

def send(sock, text):
    """Send one message: header (length) + the message itself."""
    data = text.encode('utf-8', errors='replace')
    header = str(len(data)).encode('utf-8').ljust(HEADERSIZE)
    sock.sendall(header + data)

def recv_exact(sock, n):
    """Read exactly n bytes. Return None if the other side closed."""
    data = b''
    while len(data) < n:
        chunk = sock.recv(n-len(data))
        if not chunk:
            return None 
        data += chunk
    return data

def recv_message(sock):
    """Read one full message. Return None if the client left."""
    header = recv_exact(sock, HEADERSIZE)
    # If there is no header, the client closed the connection.
    if header is None:
        return None
    msg = recv_exact(sock, int(header.decode('utf-8').strip()))
    # If there is no message body, the client closed the connection.
    if msg is None:
        return None
    return msg.decode('utf-8', errors='replace')

def broadcast(text, sender):
    """Send text to every client except the sender."""
    with clients_lock:
        for name, c in list(clients.items()):
            # Do not send the message back to the sender.
            if c is not sender:
                try:
                    send(c, text)
                # If sending fails, the client has left, so remove it.
                except OSError:
                    del clients[name]

def forward_file(conn, name, message):
    """Forward a file to the intended recipient."""
    try:
        file_info = json.loads(message)
        recipient = file_info['recipient']

        with clients_lock:
            if recipient not in clients:
                send(conn, f'User {recipient} not found.')
                return

            # Include the sender's username with the file.
            file_info['sender'] = name

            # Forward the file to the recipient.
            send(clients[recipient], '/file ' + json.dumps(file_info))
            send(conn, f'File forwarded to {recipient}.')

    except (ValueError, KeyError, TypeError, OSError) as e:
        print(f'File transfer error: {e}')

def handle_client(conn, addr):
    """One thread per client: read messages and relay them."""
    name = None
    try:
        # The first message from a client is its username.
        name = recv_message(conn)
        if name is None:
            return
        name = name.strip()

        with clients_lock:
            # Reject names that are empty, have spaces, or are already taken.
            if not name or ' ' in name or name in clients:
                send(conn, 'Username is empty, has spaces, or is taken.')
                # Stop the cleanup from removing the client who already has this name.
                name = None
                return
            # Save the client under its unique username.
            clients[name] = conn
            send(conn, f'Welcome, {name}! Use /msg name text for private messages or /sendfile name filepath to send files.')

        print(f'{name} joined from {addr}')
        
        while True:
            text = recv_message(conn)
            if text is None:
                break
            # File transfer: send a file to one user.
            if text.startswith('/file '):
                forward_file(conn, name, text[6:])

            # Private message: /msg name text
            elif text.startswith('/msg '):
                parts = text.split(' ', 2)
                with clients_lock:
                    if len(parts) < 3:
                        send(conn, 'Usage: /msg name message')
                    elif parts[1] not in clients:
                        send(conn, f'User {parts[1]} not found.')
                    else:
                        send(clients[parts[1]], f'[private] {name}: {parts[2]}')
            # Normal message: send to everyone else.
            else:
                print(f'{name}: {text}')
                broadcast(f'{name}: {text}', conn)
    except (OSError, ValueError):
        pass
    finally:
        with clients_lock:
            if name and clients.get(name) is conn:
                del clients[name]
        conn.close()
        print(f'Client {addr} disconnected.')

# Create a TCP socket.
serverSocket = socket(AF_INET, SOCK_STREAM)
serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)  # allow reusing the port right away

# Assign the socket a port on this computer.
serverSocket.bind(('',serverPort))
serverSocket.listen()
print('The server is ready to receive')

try:
    while True:
        conn, addr = serverSocket.accept()
        print(f'Connected to client at {addr}')
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
# Ctrl + C stops the server.
except KeyboardInterrupt:
    pass
# Always close the server socket when the program ends.
finally:
    serverSocket.close()
    print('Server closed.')