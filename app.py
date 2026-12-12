import os
import random
import string
import urllib.request
import xml.etree.ElementTree as ET
from flask import Flask, render_template_string, request, jsonify, send_from_directory

app = Flask(__name__)
rooms = {}

HTML_CODE = """<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="575d05425bf3abfc8d7f4e2424528fa98a8864fe" content="575d05425bf3abfc8d7f4e2424528fa98a8864fe" />
    <title>गुप्त ग्रुप चैट</title>
    <style>
        body { background-color: #121212; color: #ffffff; font-family: Arial, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
        .container { background-color: #1e1e1e; padding: 25px; border-radius: 12px; width: 90%; max-width: 400px; text-align: center; box-shadow: 0 4px 15px rgba(0,0,0,0.5); }
        input { width: 90%; padding: 12px; margin: 10px 0; border-radius: 6px; border: 1px solid #333; background-color: #2c2c2c; color: white; font-size: 16px; }
        .btn-green { width: 96%; padding: 12px; background-color: #00c853; color: white; border: none; border-radius: 6px; font-size: 16px; font-weight: bold; cursor: pointer; margin-top: 10px; }
        .btn-blue { width: 96%; padding: 12px; background-color: #2979ff; color: white; border: none; border-radius: 6px; font-size: 16px; font-weight: bold; cursor: pointer; margin-top: 10px; }
        #status { margin-top: 12px; font-size: 14px; color: #00e676; }
        #chat-box { display: none; text-align: left; }
        #messages { height: 260px; overflow-y: auto; background: #252525; padding: 10px; border-radius: 6px; margin-bottom: 10px; }
        .msg { margin: 6px 0; padding: 8px 10px; background: #333333; border-radius: 6px; word-wrap: break-word; }
        .code-display { background: #2e7d32; padding: 10px; border-radius: 6px; text-align: center; margin-bottom: 10px; font-weight: bold; font-size: 17px; letter-spacing: 1px; }
    </style>
</head>
<body>
<div class="container" id="login-box">
    <h2>गुप्त ग्रुप चैट</h2>
    <input type="text" id="username" placeholder="अपना नाम लिखें">
    <button class="btn-green" onclick="startWithFirstAd(createRoom)">नया यूनिक कोड बनाएं</button>
    <p>या</p>
    <input type="text" id="room-code" placeholder="दोस्त का भेजा कोड डालें">
    <button class="btn-blue" onclick="startWithFirstAd(joinRoom)">कोड से चैट में जुड़ें</button>
    <div id="status">चैट तैयार है! अपना नाम लिखकर बटन दबाएं।</div>
</div>
<div class="container" id="chat-box">
    <div class="code-display" id="active-code">रूम कोड: </div>
    <div id="messages"></div>
    <input type="text" id="msg-input" placeholder="संदेश लिखें...">
    <button class="btn-green" onclick="sendMessage()">भेजें</button>
</div>
<div id="adModal" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.95); z-index:9999; justify-content:center; align-items:center; flex-direction:column;">
    <div style="width:92%; max-width:450px; background:#111; padding:14px; border-radius:10px; text-align:center; border:1px solid #444;">
        <p id="ad-timer-text" style="color:#ffeb3b; font-size:14px; margin:0 0 10px 0;">विज्ञापन चल रहा है... (5 सेकंड बाद बंद कर सकते हैं)</p>
        <div id="video-wrapper" style="width:100%; min-height:200px; background:#000; display:flex; justify-content:center; align-items:center; border-radius:6px; overflow:hidden;"></div>
        <button id="closeAdBtn" onclick="closeVideoAd()" style="display:none; margin-top:14px; padding:10px 24px; background:#ff3b30; color:#fff; border:none; border-radius:6px; font-size:15px; font-weight:bold; cursor:pointer;">विज्ञापन बंद करें (Close) ✖</button>
    </div>
</div>
<script>
    const THREE_MINUTES = 180000;
    let pendingAction = null;
    let adCloseBtnTimer = null;
    let adAutoEndTimer = null;
    let chatAdInterval = null;
    let isAdPlaying = false;

    function startWithFirstAd(actionFunc) {
        const nameVal = document.getElementById("username").value.trim();
        if (!nameVal) { alert("कृपया पहले अपना नाम लिखें!"); return; }
        if (actionFunc === joinRoom) {
            const codeVal = document.getElementById("room-code").value.trim();
            if (!codeVal) { alert("कृपया दोस्त का भेजा कोड डालें!"); return; }
        }
        pendingAction = actionFunc;
        showVideoAd();
    }

    function startChatAdLoop() {
        if (chatAdInterval) clearInterval(chatAdInterval);
        chatAdInterval = setInterval(function() {
            if (!isAdPlaying) { showVideoAd(); }
        }, THREE_MINUTES);
    }

    function showVideoAd() {
        isAdPlaying = true;
        const modal = document.getElementById("adModal");
        const closeBtn = document.getElementById("closeAdBtn");
        const wrapper = document.getElementById("video-wrapper");

        modal.style.display = "flex";
        closeBtn.style.display = "none";
        wrapper.innerHTML = '<p style="color:#aaa; padding:40px 10px;">विज्ञापन लोड हो रहा है...</p>';

        clearTimeout(adCloseBtnTimer);
        clearTimeout(adAutoEndTimer);

        // ठीक 5 सेकंड बाद ही Close बटन दिखेगा (उससे पहले बॉक्स बंद नहीं होगा)
        adCloseBtnTimer = setTimeout(function() {
            closeBtn.style.display = "inline-block";
        }, 5000);

        // यदि यूज़र बंद न करे, तो 20 सेकंड बाद अपने आप बंद होकर चैट खुल जाएगी
        adAutoEndTimer = setTimeout(function() {
            closeVideoAd();
        }, 20000);

        // हमारे Python सर्वर से HilltopAds का असली वीडियो और क्लिक लिंक मंगवाएं
        fetch("/get_vast_video")
        .then(res => res.json())
        .then(data => {
            if (data.video_url) {
                wrapper.innerHTML = '<video id="real-ad-vid" src="' + data.video_url + '" muted playsinline autoplay loop style="width:100%; height:auto; cursor:pointer;"></video>';
                const vid = document.getElementById("real-ad-vid");
                vid.play().catch(() => {});
                if (data.click_url) {
                    vid.onclick = function() { window.open(data.click_url, "_blank"); };
                }
            } else {
                wrapper.innerHTML = '<div style="padding:30px; color:#fff;"><h3>प्रायोजित विज्ञापन</h3><p style="font-size:13px; color:#bbb;">कृपया 5 सेकंड प्रतीक्षा करें...</p></div>';
            }
        })
        .catch(() => {
            wrapper.innerHTML = '<div style="padding:30px; color:#fff;"><h3>प्रायोजित विज्ञापन</h3><p style="font-size:13px; color:#bbb;">कृपया 5 सेकंड प्रतीक्षा करें...</p></div>';
        });
    }

    function closeVideoAd() {
        isAdPlaying = false;
        clearTimeout(adCloseBtnTimer);
        clearTimeout(adAutoEndTimer);
        document.getElementById("adModal").style.display = "none";
        document.getElementById("video-wrapper").innerHTML = "";
        if (pendingAction) {
            const fn = pendingAction;
            pendingAction = null;
            fn();
        }
    }

    let currentRoom = "";
    let myName = "";
    let lastCount = 0;
    const statusDiv = document.getElementById("status");

    function createRoom() {
        myName = document.getElementById("username").value.trim();
        statusDiv.style.color = "#ffeb3b";
        statusDiv.innerText = "नया कोड बन रहा है, कृपया रुकें...";
        fetch("/create_room", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: myName })
        }).then(res => res.json()).then(data => { if (data.status === "ok") { openChat(data.room); } })
        .catch(() => { statusDiv.style.color = "#ff5252"; statusDiv.innerText = "नेटवर्क धीमा है, कृपया दोबारा बटन दबाएं।"; });
    }

    function joinRoom() {
        myName = document.getElementById("username").value.trim();
        const code = document.getElementById("room-code").value.trim().toUpperCase();
        statusDiv.style.color = "#ffeb3b";
        statusDiv.innerText = "चैट में जुड़ रहे हैं...";
        fetch("/join_room", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: myName, room: code })
        }).then(res => res.json()).then(data => {
            if (data.status === "ok") { openChat(data.room); }
            else { statusDiv.style.color = "#ff5252"; statusDiv.innerText = data.msg; alert(data.msg); }
        }).catch(() => { statusDiv.style.color = "#ff5252"; statusDiv.innerText = "नेटवर्क धीमा है, कृपया दोबारा प्रयास करें।"; });
    }

    function openChat(room) {
        currentRoom = room;
        document.getElementById("login-box").style.display = "none";
        document.getElementById("chat-box").style.display = "block";
        document.getElementById("active-code").innerText = "आपका यूनिक कोड: " + currentRoom;
        loadMessages();
        setInterval(loadMessages, 1500);
        startChatAdLoop();
    }

    function sendMessage() {
        const input = document.getElementById("msg-input");
        const msg = input.value.trim();
        if (!msg || !currentRoom) return;
        input.value = "";
        fetch("/send_message", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ room: currentRoom, username: myName, msg: msg })
        }).then(() => loadMessages());
    }

    function loadMessages() {
        if (!currentRoom) return;
        fetch("/get_messages/" + currentRoom).then(res => res.json()).then(data => {
            if (data.messages && data.messages.length !== lastCount) {
                lastCount = data.messages.length;
                const messagesDiv = document.getElementById("messages");
                messagesDiv.innerHTML = data.messages.map(m => '<div class="msg"><strong>' + m.username + ':</strong> ' + m.msg + '</div>').join("");
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
            }
        });
    }
</script>
</body>
</html>"""

def generate_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

@app.route('/')
def index():
    return render_template_string(HTML_CODE)

@app.route('/get_vast_video')
def get_vast_video():
    vast_url = "https://" + "butterygrandmother" + ".com/dUm/F/z.d/G/NdvcZ/GpUi/Hetmd9duHZcU-lQkaP/TYc/3/MRjTIDz/ODTPcitnNpzNc/y/MDjkQVwQMGQt"
    try:
        req = urllib.request.Request(vast_url, headers={'User-Agent': 'Mozilla/5.0'})
        xml_data = urllib.request.urlopen(req, timeout=5).read()
        root = ET.fromstring(xml_data)
        video_url = ""
        click_url = ""
        for mf in root.findall('.//MediaFile'):
            if mf.attrib.get('type') == 'video/mp4' and mf.text:
                video_url = mf.text.strip()
                break
        ct = root.find('.//ClickThrough')
        if ct is not None and ct.text:
            click_url = ct.text.strip()
        imp = root.find('.//Impression')
        if imp is not None and imp.text:
            try:
                urllib.request.urlopen(imp.text.strip(), timeout=2)
            except Exception:
                pass
        return jsonify({'video_url': video_url, 'click_url': click_url})
    except Exception:
        return jsonify({'video_url': '', 'click_url': ''})

@app.route('/sw.js')
def monetag_sw():
    return send_from_directory('.', 'sw.js')

@app.route('/create_room', methods=['POST'])
def create_room():
    data = request.get_json()
    username = data.get('username', 'यूज़र')
    room = generate_code()
    rooms[room] = [{'username': 'सिस्टम', 'msg': f'{username} ने चैट रूम बनाया है।'}]
    return jsonify({'status': 'ok', 'room': room})

@app.route('/join_room', methods=['POST'])
def join_room():
    data = request.get_json()
    username = data.get('username', 'यूज़र')
    room = data.get('room', '').strip().upper()
    if room in rooms:
        rooms[room].append({'username': 'सिस्टम', 'msg': f'{username} चैट में शामिल हुए।'})
        return jsonify({'status': 'ok', 'room': room})
    return jsonify({'status': 'error', 'msg': 'गलत कोड! कृपया सही कोड डालें या नया कोड बनाएं।'})

@app.route('/send_message', methods=['POST'])
def send_message():
    data = request.get_json()
    room = data.get('room')
    username = data.get('username')
    msg = data.get('msg')
    if room in rooms and msg:
        rooms[room].append({'username': username, 'msg': msg})
    return jsonify({'status': 'ok'})

@app.route('/get_messages/<room>')
def get_messages(room):
    return jsonify({'messages': rooms.get(room, [])})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
