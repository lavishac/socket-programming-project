from socket import *
import threading
import os
import signal
import base64
import json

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

# Read the file in binary mode and encode it before sending.
def send_file(sock, recipient, filepath):
    """Read a file and send it to another user."""
    try:
        with open(filepath, 'rb') as file:
            data = file.read()

        file_message = {
            'recipient': recipient,
            'filename': os.path.basename(filepath),
            'data': base64.b64encode(data).decode('ascii')
        }

        send(sock, '/file ' + json.dumps(file_message))
        print('File transfer requested.')

    except OSError as e:
        print(f'Unable to send file: {e}')

def recv_exact(sock, n):
    """Read exactly n bytes. Return None if the other side closed."""
    data = b''
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:       
            return None
        data += chunk
    return data

# Decode the received file and save it to the received_files folder.
def receive_file(message):
    """Decode and save a received file."""
    try:
        file_info = json.loads(message)
        filename = os.path.basename(file_info['filename'])
        data = base64.b64decode(file_info['data'], validate=True)

        os.makedirs('received_files', exist_ok=True)

        filepath = os.path.join('received_files', filename)

        with open(filepath, 'xb') as file:
            file.write(data)

        print(f"File received from {file_info['sender']}")
        print(f"File saved to: {filepath}")

    except FileExistsError:
        print('A file with this name already exists.')
    except (OSError, ValueError, KeyError) as e:
        print(f'Unable to receive file: {e}')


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
    # Group messages, private messages, and files arrive here.
    # Check if the message contains a file or regular text.
        text = msg.decode('utf-8', errors='replace')

        if text.startswith('/file '):
            receive_file(text[6:])
        else:
            print(text)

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
# Normal text goes to everyone else in the chat.
# "/msg username text" sends a private message.
# "/sendfile username filepath" sends a file to one user.
try:
    while True:                 # infinite loop: send many messages in a row
        message = input()
        if message.startswith('/sendfile '):
            parts = message.split(' ', 2)

            if len(parts) == 3:
                send_file(clientSocket, parts[1], parts[2])
            else:
                print('Usage: /sendfile username filepath')

        elif message:
            send(clientSocket, message)
except (KeyboardInterrupt, EOFError, OSError):
    pass                       
finally:
    clientSocket.close()
    print('Client closed.')