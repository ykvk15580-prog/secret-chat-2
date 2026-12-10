import os
import random
import string
from flask import Flask, render_template_string, request
from flask_socketio import SocketIO, join_room, leave_room

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret_key_999'
socketio = SocketIO(app, cors_allowed_origins="*")

active_rooms = {}

HTML_PAGE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>गुप्त ग्रुप चैट</title>
    <script src="/socket.io/socket.io.js"></script>
    <style>
        body { font-family: sans-serif; background: #121212; color: white; margin: 0; padding: 20px; text-align: center; }
        .box { background: #1e1e1e; padding: 20px; border-radius: 10px; max-width: 400px; margin: auto; }
        input, button { width: 90%; padding: 12px; margin: 8px 0; border-radius: 5px; border: none; font-size: 16px; }
        input { background: #2c2c2c; color: white; }
        button { background: #00c853; color: white; font-weight: bold; cursor: pointer; }
        button.secondary { background: #2979ff; }
        #chat-screen { display: none; }
        #messages { height: 300px; overflow-y: auto; background: #181818; padding: 10px; border-radius: 5px; text-align: left; margin-bottom: 10px; border: 1px solid #333; }
        .msg { margin: 5px 0; padding: 8px; background: #262626; border-radius: 5px; word-wrap: break-word; }
        .sys-msg { color: #ffab00; font-size: 13px; text-align: center; }
        .code-badge { background: #ff3d00; padding: 5px 10px; border-radius: 5px; font-weight: bold; letter-spacing: 2px; }
    </style>
</head>
<body>

<div class="box" id="login-screen">
    <h2>गुप्त ग्रुप चैट</h2>
    <input type="text" id="username" placeholder="अपना नाम लिखें" required>
    <hr style="border-color: #333;">
    <button onclick="createRoom()">नया यूनिक कोड बनाएं</button>
    <p>या</p>
    <input type="text" id="room-code-input" placeholder="दोस्त का भेजा कोड डालें" style="text-transform: uppercase;">
    <button class="secondary" onclick="joinExistingRoom()">कोड से चैट में जुड़ें</button>
</div>

<div class="box" id="chat-screen">
    <div>रूम कोड: <span class="code-badge" id="display-code"></span></div>
    <p style="font-size: 12px; color: #aaa;">यह कोड अपने दोस्तों को भेजें। सबके ऑफलाइन होते ही चैट और कोड मिट जाएंगे।</p>
    <div id="messages"></div>
    <input type="text" id="msg-input" placeholder="मैसेज लिखें...">
    <button onclick="sendMessage()">भेजें</button>
</div>

<script>
    const socket = io();
    let currentRoom = "";
    let myName = "";

    function createRoom() {
        myName = document.getElementById('username').value.trim();
        if (!myName) return alert("कृपया पहले अपना नाम लिखें!");
        socket.emit('create_room', { username: myName });
    }

    function joinExistingRoom() {
        myName = document.getElementById('username').value.trim();
        let code = document.getElementById('room-code-input').value.trim().toUpperCase();
        if (!myName || !code) return alert("नाम और कोड दोनों लिखें!");
        socket.emit('join_existing', { username: myName, room: code });
    }

    socket.on('room_joined', function(data) {
        currentRoom = data.room;
        document.getElementById('login-screen').style.display = 'none';
        document.getElementById('chat-screen').style.display = 'block';
        document.getElementById('display-code').innerText = currentRoom;
    });

    socket.on('error_msg', function(data) {
        alert(data.msg);
    });

    function sendMessage() {
        let input = document.getElementById('msg-input');
        let text = input.value.trim();
        if (text) {
            socket.emit('send_msg', { room: currentRoom, username: myName, msg: text });
            input.value = '';
        }
    }

    socket.on('receive_msg', function(data) {
        let msgBox = document.getElementById('messages');
        let div = document.createElement('div');
        if (data.system) {
            div.className = 'sys-msg';
            div.innerText = data.msg;
        } else {
            div.className = 'msg';
            div.innerHTML = `<b>${data.username}:</b> ${data.msg}`;
        }
        msgBox.appendChild(div);
        msgBox.scrollTop = msgBox.scrollHeight;
    });
</script>

</body>
</html>
"""

def generate_unique_code():
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choices(chars, k=8))
    if code in active_rooms:
        return generate_unique_code()
    return code

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@socketio.on('create_room')
def handle_create(data):
    username = data['username']
    room = generate_unique_code()
    active_rooms[room] = 1
    join_room(room)
    
    request.sid_room = room
    request.sid_user = username
    
    socketio.emit('room_joined', {'room': room}, to=request.sid)
    socketio.emit('receive_msg', {'system': True, 'msg': f'{username} ने नया चैट रूम बनाया।'}, to=room)

@socketio.on('join_existing')
def handle_join(data):
    username = data['username']
    room = data['room']
    
    if room in active_rooms:
        active_rooms[room] += 1
        join_room(room)
        request.sid_room = room
        request.sid_user = username
        
        socketio.emit('room_joined', {'room': room}, to=request.sid)
        socketio.emit('receive_msg', {'system': True, 'msg': f'{username} चैट में जुड़ गए हैं।'}, to=room)
    else:
        socketio.emit('error_msg', {'msg': 'यह कोड गलत है या चैट खत्म हो चुकी है!'}, to=request.sid)

@socketio.on('send_msg')
def handle_message(data):
    room = data['room']
    if room in active_rooms:
        socketio.emit('receive_msg', {'system': False, 'username': data['username'], 'msg': data['msg']}, to=room)

@socketio.on('disconnect')
def handle_disconnect():
    room = getattr(request, 'sid_room', None)
    username = getattr(request, 'sid_user', 'कोई सदस्य')
    
    if room and room in active_rooms:
        active_rooms[room] -= 1
        leave_room(room)
        
        if active_rooms[room] <= 0:
            del active_rooms[room]
        else:
            socketio.emit('receive_msg', {'system': True, 'msg': f'{username} ऑफलाइन हो गए।'}, to=room)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host='0.0.0.0', port=port, allow_unsafe_werkzeug=True)
  
