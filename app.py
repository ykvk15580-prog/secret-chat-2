import os
import random
import string
from flask import Flask, render_template_string
from flask_socketio import SocketIO, join_room, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret_chat_key_123'
socketio = SocketIO(app, cors_allowed_origins="*")

active_rooms = set()

HTML_CODE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>गुप्त ग्रुप चैट</title>
    <script src="https://socket.io"></script>
    <style>
        body {
            background-color: #121212;
            color: #ffffff;
            font-family: Arial, sans-serif;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            margin: 0;
        }
        .container {
            background-color: #1e1e1e;
            padding: 25px;
            border-radius: 12px;
            width: 90%;
            max-width: 400px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(0,0,0,0.5);
        }
        input {
            width: 90%;
            padding: 12px;
            margin: 10px 0;
            border-radius: 6px;
            border: 1px solid #333;
            background-color: #2c2c2c;
            color: white;
            font-size: 16px;
        }
        .btn-green {
            width: 96%;
            padding: 12px;
            background-color: #00c853;
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            margin-top: 10px;
        }
        .btn-blue {
            width: 96%;
            padding: 12px;
            background-color: #2979ff;
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            margin-top: 10px;
        }
        #chat-box {
            display: none;
            text-align: left;
        }
        #messages {
            height: 250px;
            overflow-y: auto;
            background: #252525;
            padding: 10px;
            border-radius: 6px;
            margin-bottom: 10px;
        }
        .msg {
            margin: 5px 0;
            padding: 6px 10px;
            background: #333;
            border-radius: 5px;
        }
        .code-display {
            background: #2e7d32;
            padding: 8px;
            border-radius: 5px;
            text-align: center;
            margin-bottom: 10px;
            font-weight: bold;
        }
    </style>
</head>
<body>

<div class="container" id="login-box">
    <h2>गुप्त ग्रुप चैट</h2>
    <input type="text" id="username" placeholder="अपना नाम लिखें">
    <button class="btn-green" onclick="createRoom()">नया यूनिक कोड बनाएं</button>
    <p>या</p>
    <input type="text" id="room-code" placeholder="दोस्त का भेजा कोड डालें">
    <button class="btn-blue" onclick="joinRoom()">कोड से चैट में जुड़ें</button>
</div>

<div class="container" id="chat-box">
    <div class="code-display" id="active-code">रूम कोड: </div>
    <div id="messages"></div>
    <input type="text" id="msg-input" placeholder="संदेश लिखें...">
    <button class="btn-green" onclick="sendMessage()">भेजें</button>
</div>

<script>
    const socket = io();
    let currentRoom = "";
    let myName = "";

    function createRoom() {
        myName = document.getElementById("username").value.trim();
        if (!myName) {
            alert("कृपया पहले अपना नाम लिखें!");
            return;
        }
        socket.emit("create_room", { username: myName });
    }

    function joinRoom() {
        myName = document.getElementById("username").value.trim();
        const code = document.getElementById("room-code").value.trim().toUpperCase();
        if (!myName || !code) {
            alert("कृपया अपना नाम और कोड दोनों डालें!");
            return;
        }
        socket.emit("join_room", { username: myName, room: code });
    }

    socket.on("room_joined", function(data) {
        currentRoom = data.room;
        document.getElementById("login-box").style.display = "none";
        document.getElementById("chat-box").style.display = "block";
        document.getElementById("active-code").innerText = "आपका यूनिक कोड: " + currentRoom;
    });

    socket.on("error_msg", function(data) {
        alert(data.msg);
    });

    function sendMessage() {
        const input = document.getElementById("msg-input");
        const msg = input.value.trim();
        if (msg && currentRoom) {
            socket.emit("send_message", { room: currentRoom, username: myName, msg: msg });
            input.value = "";
        }
    }

    socket.on("receive_message", function(data) {
        const messagesDiv = document.getElementById("messages");
        const p = document.createElement("div");
        p.className = "msg";
        p.innerHTML = "<strong>" + data.username + ":</strong> " + data.msg;
        messagesDiv.appendChild(p);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    });
</script>

</body>
</html>
"""

def generate_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

@app.route('/')
def index():
    return render_template_string(HTML_CODE)

@socketio.on('create_room')
def handle_create(data):
    username = data.get('username')
    room = generate_code()
    active_rooms.add(room)
    join_room(room)
    emit('room_joined', {'room': room})
    emit('receive_message', {'username': 'सिस्टम', 'msg': f'{username} ने चैट रूम बनाया है।'}, room=room)

@socketio.on('join_room')
def handle_join(data):
    username = data.get('username')
    room = data.get('room')
    if room in active_rooms:
        join_room(room)
        emit('room_joined', {'room': room})
        emit('receive_message', {'username': 'सिस्टम', 'msg': f'{username} चैट में शामिल हुए।'}, room=room)
    else:
        emit('error_msg', {'msg': 'गलत कोड! कृपया सही कोड डालें या नया कोड बनाएं।'})

@socketio.on('send_message')
def handle_message(data):
    room = data.get('room')
    username = data.get('username')
    msg = data.get('msg')
    emit('receive_message', {'username': username, 'msg': msg}, room=room)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port)
