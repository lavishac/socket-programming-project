from socket import *
import threading
import os
import signal

# Fixed header size for messages.
# The header tells the other side how long the message is.
HEADERSIZE = 64
serverName = '127.0.0.1'  
serverPort = 19000       

def send(sock, text):
    """Send one message: header (length) + the message itself."""
    data = text.encode('utf-8', errors='replace')                         
    header = str(len(data)).encode('utf-8').ljust(HEADERSIZE)  
    sock.sendall(header + data)

def recv_exact(sock, n):
    """Read exactly n bytes. Return None if the other side closed."""
    data = b''
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:       
            return None
        data += chunk
    return data

def receive_loop(sock):
    """Listen for messages forever."""
    while True:
        header = recv_exact(sock, HEADERSIZE)   # first read the length
        if header is None:
            print('\nServer disconnected.')
            os.kill(os.getpid(), signal.SIGINT)
            break
        msg_length = int(header.decode('utf-8').strip())
        msg = recv_exact(sock, msg_length)      # then read the message
        if msg is None:
            print('\nServer disconnected.')
            os.kill(os.getpid(), signal.SIGINT)
            break
        # Group messages and private messages both arrive here.
        # Private messages already start with "[private]" from the server.
        print(msg.decode('utf-8', errors='replace'))

# Create a TCP socket and connect to the server.
clientSocket = socket(AF_INET, SOCK_STREAM)
clientSocket.connect((serverName, serverPort))
print(f'Connected to server at {serverName}:{serverPort}')

# Keep asking until the username is not empty and has no spaces.
while True:
    username = input('Enter your username (no spaces): ').strip()
    if username and ' ' not in username:
        break
    print('Username cannot be empty or have spaces.')

# The server uses the username to know who this client is.
send(clientSocket, username)

# Start the receive loop in a separate thread.
receiver = threading.Thread(target=receive_loop, args=(clientSocket,), daemon=True)
receiver.start()

# Read what the user types and send it.
# Normal text goes to everyone. "/msg username text" goes to one user only.
try:
    while True:                 # infinite loop: send many messages in a row
        message = input()
        if message:             # ignore empty lines
            send(clientSocket, message)
except (KeyboardInterrupt, EOFError, OSError):
    pass                       
finally:
    clientSocket.close()
    print('Client closed.')