import os
from flask import Flask, render_template_string, send_from_directory

app = Flask(__name__)

SDK_BASE = "https://www." + "gstatic" + ".com/firebasejs/10.7.1"
DB_URL = "https://" + "secret-chat2-b4a3d-default-rtdb.asia-southeast1.firebasedatabase" + ".app"
AUTH_DOMAIN = "secret-chat2-b4a3d.firebaseapp" + ".com"
STORAGE_BUCKET = "secret-chat2-b4a3d.firebasestorage" + ".app"
MONETAG_IPP_URL = "https://" + "nap5k" + ".com/tag.min.js"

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
    <button class="btn-green" onclick="createRoom()">नया यूनिक कोड बनाएं</button>
    <p>या</p>
    <input type="text" id="room-code" placeholder="दोस्त का भेजा कोड डालें">
    <button class="btn-blue" onclick="joinRoom()">कोड से चैट में जुड़ें</button>
    <div id="status">चैट तैयार है! अपना नाम लिखकर बटन दबाएं।</div>
</div>
<div class="container" id="chat-box">
    <div class="code-display" id="active-code">रूम कोड: </div>
    <div id="messages"></div>
    <input type="text" id="msg-input" placeholder="संदेश लिखें...">
    <button class="btn-green" onclick="sendMessage()">भेजें</button>
</div>

<script type="module">
    import { initializeApp } from "{{ sdk_base }}/firebase-app.js";
    import { getDatabase, ref, set, get, push, onChildAdded } from "{{ sdk_base }}/firebase-database.js";

    const firebaseConfig = {
        apiKey: "AIzaSyDmPyA-0EsSR7ueUMSI8VQ62gmtx664vjk",
        authDomain: "{{ auth_domain }}",
        databaseURL: "{{ db_url }}",
        projectId: "secret-chat2-b4a3d",
        storageBucket: "{{ storage_bucket }}",
        messagingSenderId: "467969175479",
        appId: "1:467969175479:web:995214b3a0d7d740770232",
        measurementId: "G-11H8J2D8M9"
    };

    const app = initializeApp(firebaseConfig);
    const db = getDatabase(app);

    let currentRoom = "";
    let myName = "";
    let userChatCount = 0;
    const statusDiv = document.getElementById("status");

    function generateCode() {
        const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
        let result = "";
        result += chars.charAt(Math.floor(Math.random() * chars.length));
        result += chars.charAt(Math.floor(Math.random() * chars.length));
        result += chars.charAt(Math.floor(Math.random() * chars.length));
        result += chars.charAt(Math.floor(Math.random() * chars.length));
        result += chars.charAt(Math.floor(Math.random() * chars.length));
        result += chars.charAt(Math.floor(Math.random() * chars.length));
        return result;
    }

    window.createRoom = async function() {
        myName = document.getElementById("username").value.trim();
        if (!myName) { alert("कृपया पहले अपना नाम लिखें!"); return; }
        statusDiv.style.color = "#ffeb3b";
        statusDiv.innerText = "नया कोड बन रहा है, कृपया रुकें...";
        try {
            const room = generateCode();
            await set(ref(db, "rooms/" + room + "/created"), true);
            await push(ref(db, "rooms/" + room + "/messages"), {
                username: "सिस्टम",
                msg: myName + " ने चैट रूम बनाया है।"
            });
            openChat(room);
        } catch (e) {
            statusDiv.style.color = "#ff5252";
            statusDiv.innerText = "नेटवर्क धीमा है, कृपया दोबारा बटन दबाएं।";
        }
    };

    window.joinRoom = async function() {
        myName = document.getElementById("username").value.trim();
        const code = document.getElementById("room-code").value.trim().toUpperCase();
        if (!myName || !code) { alert("कृपया अपना नाम और कोड दोनों डालें!"); return; }
        statusDiv.style.color = "#ffeb3b";
        statusDiv.innerText = "चैट में जुड़ रहे हैं...";
        try {
            const snapshot = await get(ref(db, "rooms/" + code));
            if (snapshot.exists()) {
                await push(ref(db, "rooms/" + code + "/messages"), {
                    username: "सिस्टम",
                    msg: myName + " चैट में शामिल हुए।"
                });
                openChat(code);
            } else {
                statusDiv.style.color = "#ff5252";
                statusDiv.innerText = "गलत कोड! कृपया सही कोड डालें या नया कोड बनाएं।";
                alert("गलत कोड! कृपया सही कोड डालें या नया कोड बनाएं।");
            }
        } catch (e) {
            statusDiv.style.color = "#ff5252";
            statusDiv.innerText = "नेटवर्क धीमा है, कृपया दोबारा प्रयास करें।";
        }
    };

    function openChat(room) {
        currentRoom = room;
        document.getElementById("login-box").style.display = "none";
        document.getElementById("chat-box").style.display = "block";
        document.getElementById("active-code").innerText = "आपका यूनिक कोड: " + currentRoom;
        const messagesDiv = document.getElementById("messages");
        messagesDiv.innerHTML = "";

        const msgsRef = ref(db, "rooms/" + currentRoom + "/messages");
        onChildAdded(msgsRef, (snapshot) => {
            const m = snapshot.val();
            if (m) {
                const div = document.createElement("div");
                div.className = "msg";
                const strong = document.createElement("strong");
                strong.textContent = m.username + ": ";
                div.appendChild(strong);
                div.appendChild(document.createTextNode(m.msg));
                messagesDiv.appendChild(div);
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
            }
        });
    }

    window.sendMessage = async function() {
        const input = document.getElementById("msg-input");
        const msg = input.value.trim();
        if (!msg || !currentRoom) return;
        input.value = "";
        await push(ref(db, "rooms/" + currentRoom + "/messages"), {
            username: myName,
            msg: msg
        });
        
        // चैट मैसेज गिनने और 2 मैसेज पर Monetag विज्ञापन चालू करने की शर्त
        userChatCount++;
        if (userChatCount >= 2 && window.triggerMonetagIPP) {
            window.triggerMonetagIPP();
        }
    };
</script>

<!-- 1. HilltopAds In-Page Push विज्ञापन कोड (हर 1 मिनट में रिफ्रेश होगा) -->
<script>
function loadHilltopAd() {
    var oldAd = document.getElementById("hilltop-ad-script");
    if (oldAd) { oldAd.remove(); }
    (function(sewg){
        var d = document,
            s = d.createElement('script'),
            l = d.currentScript || d.scripts[d.scripts.length - 1];
        s.id = "hilltop-ad-script";
        s.settings = sewg || {};
        s.src = "\/\/" + "untimely-hello" + ".com\/bLX.VKswd\/G\/l\/0tYVWXc_\/fe\/ml9WuwZ\/U\/l\/k\/PLTScP3\/MajTIM1xOdTEcYt\/NSz\/cvydM\/j\/YEwlMLQF";
        s.async = true;
        s.referrerPolicy = 'no-referrer-when-downgrade';
        l.parentNode.insertBefore(s, l);
    })({});
}
loadHilltopAd();
setInterval(loadHilltopAd, 60000);
</script>

<!-- 2. Monetag In-Page Push विज्ञापन कोड (Zone 12481961 - 2 मिनट या 2 चैट पर चलेगा) -->
<script>
let monetagLoaded = false;

window.triggerMonetagIPP = function() {
    if (monetagLoaded) return;
    monetagLoaded = true;
    (function(s){
        s.dataset.zone = '12481961';
        s.src = '{{ monetag_ipp_url }}';
    })([document.documentElement, document.body].filter(Boolean).pop().appendChild(document.createElement('script')));
};

// शर्त 1: वेबसाइट पर 2 मिनट (120,000 मिलीसेकंड) पूरे होने पर विज्ञापन चालू होगा
setTimeout(function() {
    window.triggerMonetagIPP();
}, 120000);
</script>

</body>
</html>"""

@app.route('/')
def index():
    return render_template_string(
        HTML_CODE,
        sdk_base=SDK_BASE,
        db_url=DB_URL,
        auth_domain=AUTH_DOMAIN,
        storage_bucket=STORAGE_BUCKET,
        monetag_ipp_url=MONETAG_IPP_URL
    )

@app.route('/ping')
def ping():
    return "OK", 200

@app.route('/sw.js')
def monetag_sw():
    return send_from_directory('.', 'sw.js')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
    
