function submitChatName(){
    const select = document.getElementById("chat-select");
    const submitBtn = document.getElementById("submit-chat-name");

    if(!select || !submitBtn) return;

    submitBtn.addEventListener("click", function(){
        const name = select.value;
        window.location.pathname = "/chat/" + name + "/";
    })
}

function goGeneralChat(){
    const btn = document.getElementById("general-chat");
    if(!btn) return;

    btn.addEventListener("click", function(){
        window.location.pathname = "/chat/" + "-1" + "/";
    })
}


function chatRoom(){
    // get room name, logm input field adn send button using ids from the template
    const roomID = JSON.parse(document.getElementById("room-id").textContent);
    const log = document.getElementById("live-chat");
    const input = document.getElementById("input-msg");
    const sendBtn = document.getElementById("send-msg");

    if (!roomID || !log || !input || !sendBtn) return;

    // create a new websocket connection 
    const chat = new WebSocket(
        (window.location.protocol === "https:" ? "wss://" : "ws://")
        + window.location.host
        + "/ws/chat/"
        + roomID
        + "/"
    );

    chat.onmessage = function(e) {
        const data = JSON.parse(e.data);
        log.value += (data.message + "\n");
    };

    chat.onclose = function(e) {
        console.error("Chat socket closed unexpectedly");
    };

    input.focus();
    // activate send button on enter key press
    input.onkeyup = function(e) {
        if (e.keyCode === 13) {
            document.querySelector("#send-msg").click();
        }
    };

    // send btn function to send message to server
    sendBtn.onclick = function(e) {
        const msg = input.value;
        chat.send(JSON.stringify({
            "message": msg
        }));
        // clear input field and focus on it after sending message
        input.value = "";
        input.focus();

        // auto scroll to the bottom of the chat log
        log.scrollTop = log.scrollHeight;
    };
}