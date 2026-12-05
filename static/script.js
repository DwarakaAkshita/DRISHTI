
let conversationHistory = [];
let orderState = null;

function addMessage(text, sender) {
    const messages = document.getElementById("messages");
    const div = document.createElement("div");

    div.className = "message " + sender;
    div.textContent = text;

    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
}

function cleanForSpeech(text) {
    return text
        .replace(/\|/g, " ")
        .replace(/\*\*/g, "")
        .replace(/\*/g, "")
        .replace(/^#{1,6}\s*/gm, "")
        .replace(/^\s*[-•]\s*/gm, "")
        .replace(/^\s*\d+\.\s*/gm, "")
        .replace(/^\s*[-|:]+\s*$/gm, "")
        .replace(/https?:\/\/\S+/g, "")
        .replace(/\s+/g, " ")
        .trim();
}

function sendMessage() {
    const input = document.getElementById("textInput");
    const text = input.value.trim();

    if (!text) return;

    addMessage(text, "user");
    input.value = "";

    sendToAI(text);
}

async function sendToAI(text) {
    const status = document.getElementById("status");
    status.textContent = "Thinking...";

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: text,
                language: document.getElementById("language").value,
                history: conversationHistory,
                order_state: orderState
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.reply || "Chat request failed.");
        }

        const reply = data.reply || "Sorry, I couldn't understand that.";

        // Update the current order progress
        orderState = data.order_state || null;

        addMessage(reply, "bot");

        // Save conversation history
        conversationHistory.push({
            role: "user",
            content: text
        });

        conversationHistory.push({
            role: "assistant",
            content: reply
        });

        if (conversationHistory.length > 24) {
            conversationHistory = conversationHistory.slice(-24);
        }

        // Speak the response
        const spokenText = cleanForSpeech(reply);

        window.speechSynthesis.cancel();

        const speech = new SpeechSynthesisUtterance(spokenText);
        speech.lang = document.getElementById("language").value;

        window.speechSynthesis.speak(speech);

        status.textContent = "Ready to listen";

    } catch (error) {
        console.error(error);
        status.textContent = "Could not connect to the server.";
    }
}

function startListening() {
    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        document.getElementById("status").textContent =
            "Voice recognition is not supported in this browser.";
        return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = document.getElementById("language").value;
    recognition.interimResults = false;

    document.getElementById("status").textContent = "Listening...";

    recognition.onresult = function(event) {
        const text = event.results[0][0].transcript;

        document.getElementById("textInput").value = text;

        addMessage(text, "user");

        sendToAI(text);
    };

    recognition.onerror = function(event) {
        document.getElementById("status").textContent =
            "Voice error: " + event.error;
    };

    recognition.onend = function() {
        document.getElementById("status").textContent = "Ready to listen";
    };

    recognition.start();
}

// Calculate total for the manual order form
async function calculateTotal() {
    const items = document.getElementById("orderItems").value.trim();
    const totalDisplay = document.getElementById("calculatedTotal");
    const status = document.getElementById("orderStatus");

    if (!items) {
        status.textContent = "Please enter your order items.";
        return;
    }

    status.textContent = "Calculating...";

    try {
        const response = await fetch("/calculate-total", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                items: items
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Could not calculate total.");
        }

        totalDisplay.textContent = "Total: ₹" + data.total;
        status.textContent = "Order total calculated successfully.";

    } catch (error) {
        status.textContent = error.message;
        totalDisplay.textContent = "Total: ₹0";
    }
}

// Place order using the manual order form
async function placeOrder() {
    const customerName =
        document.getElementById("customerName").value.trim();

    const customerPhone =
        document.getElementById("customerPhone").value.trim();

    const items =
        document.getElementById("orderItems").value.trim();

    const status = document.getElementById("orderStatus");

    if (!customerName || !customerPhone || !items) {
        status.textContent = "Please fill in all order details.";
        return;
    }

    status.textContent = "Placing your order...";

    try {
        const response = await fetch("/place-order", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                customer_name: customerName,
                phone: customerPhone,
                items: items
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Order could not be placed.");
        }

        status.textContent =
            "Order placed successfully! Order ID: " + data.order_id;

        document.getElementById("customerName").value = "";
        document.getElementById("customerPhone").value = "";
        document.getElementById("orderItems").value = "";
        document.getElementById("calculatedTotal").textContent = "Total: ₹0";

    } catch (error) {
        status.textContent = error.message;
    }
}

// Send message when Enter is pressed
document.getElementById("textInput").addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        event.preventDefault();
        sendMessage();
    }
});
