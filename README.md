CIS 457 - Socket Programming Project
Names: Jeniffer, Ipek, Lavisha
Project Description:
This project uses Python socket programming to build a TCP group chat. One server accepts many clients at the same time. Each client picks a username, and can send messages to everyone in the chat or private messages to a single user.

Files:
- server.py - Accepts many clients, keeps track of their usernames, and relays group and private messages.
- client.py - Connects to the server, picks a username, and sends/receives messages.
- README.md - Instructions for running the project.

How to Run:
1. Make sure Python 3 is installed.
2. Open one terminal for the server and one terminal for each client.
3. In the first terminal, navigate to the project folder and run:
   python3 server.py
4. In each other terminal, navigate to the same folder and run:
   python3 client.py
5. Each client enters a username (it cannot be empty, have spaces, or already be taken).
6. Type a message and press Enter to send it to everyone else in the chat.
7. To send a private message to one user, type:
   /msg username message
8. Press Ctrl+C in a client to leave the chat, or in the server terminal to stop the server.

Additional Information:
- The programs use TCP sockets.
- The server uses port 19000.
- The client connects to 127.0.0.1 (localhost).
- All programs can run on the same computer.
- The server uses one thread per client, so many clients can chat at the same time.
- Each client uses a separate thread to receive messages, so it can send and receive at the same time.
- Each message is sent with a fixed 64-byte header that holds the message length, so the receiver knows exactly how much to read.
- Empty messages (pressing Enter with nothing typed) are ignored.
