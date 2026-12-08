document.addEventListener("DOMContentLoaded", () => {
    const chatBox = document.getElementById("chat-box");
    const chatForm = document.getElementById("chat-form");
    const userInput = document.getElementById("user-input");
    const sendBtn = document.getElementById("send-btn");
    const resetBtn = document.getElementById("reset-btn");
    const suggestionChips = document.querySelectorAll(".suggestion-chip");

    let chatHistory = [];
    let isProcessing = false;

    function escapeHTML(str) {
        return str
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    function formatBotResponse(rawText) {
        let safeText = escapeHTML(rawText);
        safeText = safeText.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        safeText = safeText.replace(/\n/g, "<br>");
        return safeText;
    }

    function scrollToBottom() {
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    function appendMessage(sender, text) {
        const row = document.createElement("div");
        row.classList.add("message-row", sender === "user" ? "user-row" : "bot-row");

        if (sender === "bot") {
            const avatar = document.createElement("div");
            avatar.className = "avatar bot-avatar";
            avatar.setAttribute("aria-hidden", "true");
            avatar.innerHTML = `
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="8" width="18" height="12" rx="4"/>
                    <path d="M12 2v6"/>
                    <circle cx="9" cy="14" r="1.5" fill="currentColor"/>
                    <circle cx="15" cy="14" r="1.5" fill="currentColor"/>
                </svg>
            `;
            row.appendChild(avatar);
        }

        const bubble = document.createElement("div");
        bubble.classList.add("bubble", sender === "user" ? "user-bubble" : "bot-bubble");

        if (sender === "user") {
            bubble.textContent = text;
        } else {
            bubble.innerHTML = formatBotResponse(text);
        }

        row.appendChild(bubble);
        chatBox.appendChild(row);
        scrollToBottom();
    }

    function showTypingIndicator() {
        const row = document.createElement("div");
        row.className = "message-row bot-row";
        row.id = "typing-row";

        row.innerHTML = `
            <div class="avatar bot-avatar" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="8" width="18" height="12" rx="4"/>
                    <path d="M12 2v6"/>
                    <circle cx="9" cy="14" r="1.5" fill="currentColor"/>
                    <circle cx="15" cy="14" r="1.5" fill="currentColor"/>
                </svg>
            </div>
            <div class="bubble bot-bubble">
                <div class="typing-indicator" title="Chatbot sedang memproses jawaban...">
                    <span class="typing-dot"></span>
                    <span class="typing-dot"></span>
                    <span class="typing-dot"></span>
                </div>
            </div>
        `;

        chatBox.appendChild(row);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        const typingRow = document.getElementById("typing-row");
        if (typingRow) {
            typingRow.remove();
        }
    }

    async function sendMessage(messageText) {
        const trimmedMessage = messageText.trim();
        if (!trimmedMessage || isProcessing) return;

        isProcessing = true;
        userInput.disabled = true;
        sendBtn.disabled = true;

        appendMessage("user", trimmedMessage);
        userInput.value = "";
        showTypingIndicator();

        // Batas waktu tunggu 60 detik agar selaras dengan backend
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 60000);

        try {
            const response = await fetch("/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: trimmedMessage,
                    history: chatHistory
                }),
                signal: controller.signal
            });

            clearTimeout(timeoutId);
            const data = await response.json();
            removeTypingIndicator();

            const botReply = data.reply || "Maaf, tidak ada respons dari server.";
            appendMessage("bot", botReply);

            if (response.ok) {
                chatHistory.push({ role: "user", text: trimmedMessage });
                chatHistory.push({ role: "model", text: botReply });
            }
        } catch (error) {
            clearTimeout(timeoutId);
            removeTypingIndicator();

            if (error.name === "AbortError") {
                appendMessage(
                    "bot",
                    "Waktu tunggu habis karena jaringan atau server AI sedang lambat. Silakan kirim ulang pertanyaan Anda."
                );
            } else {
                appendMessage(
                    "bot",
                    "Gagal terhubung ke server lokal. Pastikan server Python Flask di VS Code sedang aktif dan coba lagi."
                );
            }
            console.error("Fetch error:", error);
        } finally {
            isProcessing = false;
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
        }
    }

    chatForm.addEventListener("submit", (event) => {
        event.preventDefault();
        sendMessage(userInput.value);
    });

    suggestionChips.forEach((chip) => {
        chip.addEventListener("click", () => {
            const question = chip.getAttribute("data-question");
            if (question) {
                sendMessage(question);
            }
        });
    });

    resetBtn.addEventListener("click", () => {
        if (isProcessing) return;
        chatHistory = [];
        chatBox.innerHTML = `
            <div class="message-row bot-row">
                <div class="avatar bot-avatar" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="8" width="18" height="12" rx="4"/>
                        <path d="M12 2v6"/>
                        <circle cx="9" cy="14" r="1.5" fill="currentColor"/>
                        <circle cx="15" cy="14" r="1.5" fill="currentColor"/>
                    </svg>
                </div>
                <div class="bubble bot-bubble">
                    <p>Percakapan telah diatur ulang. Ada informasi akademik Universitas Nias (UNIAS) lain yang ingin Anda tanyakan?</p>
                </div>
            </div>
        `;
        userInput.focus();
    });
});