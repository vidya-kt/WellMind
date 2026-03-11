document.addEventListener("DOMContentLoaded", () => {
  const chatForm = document.getElementById("chat-form");
  const chatWindow = document.getElementById("chat-window");
  const userInput = document.getElementById("user-input");
  const startText = document.querySelector(".start-text");
  const crisisBanner = document.getElementById("crisis-banner");
  const micButton = document.getElementById("mic-button");
  const ttsToggle = document.getElementById("tts-toggle");
  const clearChatBtn = document.getElementById("clear-chat-btn"); // New Button

  const STORAGE_KEY = CURRENT_USER_ID
    ? `wellmind_chat_history_${CURRENT_USER_ID}`
    : "wellmind_chat_history_guest";

  let chatHistory = [];

  function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, tag => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      "'": "&#39;",
      '"': "&quot;"
    }[tag]));
  }

  function stripHtml(html) {
    const tmp = document.createElement("div");
    tmp.innerHTML = html;
    return tmp.textContent || tmp.innerText || "";
  }

  function saveChatToStorage() {
  if (chatHistory.length > 200) {
    chatHistory = chatHistory.slice(chatHistory.length - 200);
}

    localStorage.setItem(STORAGE_KEY, JSON.stringify(chatHistory));
  }

  // ---------- Messages ----------
  // Added 'fromHistory' parameter to prevent speaking/saving when loading old messages
  function addMessage(sender, text, isHTML = false, fromHistory = false) {
    const messageDiv = document.createElement("div");
    messageDiv.classList.add("chat-message", sender);

    const bubble = document.createElement("div");
    bubble.classList.add("chat-bubble");
    if (isHTML) bubble.innerHTML = text.replace(/\n/g, "<br>");
    else bubble.textContent = text;

    if (sender === "bot") {
      // BOT: avatar then bubble (left)
      const botAvatar = document.createElement("div");
      botAvatar.classList.add("chat-avatar", "bot-avatar");
      botAvatar.innerHTML = '<i class="bi bi-robot"></i>';
      messageDiv.appendChild(botAvatar);
      messageDiv.appendChild(bubble);
    } else if (sender === "user") {
      // USER: bubble then avatar (row aligned to right)
      const userAvatar = document.createElement("div");
      userAvatar.classList.add("chat-avatar", "user-avatar");
      userAvatar.innerHTML = '<i class="bi bi-person-circle"></i>';
      messageDiv.appendChild(bubble);
      messageDiv.appendChild(userAvatar);
    }

    chatWindow.appendChild(messageDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;

    // Only update history array and storage if this is a NEW message
    if (!fromHistory) {
      chatHistory.push({
        role: sender === "user" ? "user" : "assistant",
        content: text
      });
      if (chatHistory.length > 20) chatHistory = chatHistory.slice(-20);

      saveChatToStorage();
    }

    // Only trigger Crisis checks and TTS for NEW bot messages (not on page reload)
    if (sender === "bot" && !fromHistory) {
      const lowerText = text.toLowerCase();
      if (
        lowerText.includes("emergency") ||
        lowerText.includes("suicide") ||
        lowerText.includes("kill") ||
        lowerText.includes("harm") ||
        lowerText.includes("helpline")
      ) {
        if (crisisBanner) {
          crisisBanner.style.display = "block";
          crisisBanner.scrollIntoView({ behavior: "smooth" });
        }
      }
      speak(stripHtml(text));
    }
  }

  // ---------- Initialize / Load History ----------
  function loadChatHistory() {
    const storedHistory = localStorage.getItem(STORAGE_KEY);

    if (storedHistory) {
      // Load existing
      chatHistory = JSON.parse(storedHistory);
      if (startText) startText.style.display = "none";

      chatHistory.forEach(msg => {
        // Map 'assistant' back to 'bot' for addMessage
        const sender = msg.role === "user" ? "user" : "bot";
        // Assume bot messages might contain HTML formatting
        const isHTML = sender === "bot";
        addMessage(sender, msg.content, isHTML, true); // true = fromHistory
      });
    } else {
      // First time visit: Show welcome
      const welcomeMsg = "Hello! I'm WellMind, your dedicated mental wellness assistant. How can I support you today?";
      addMessage("bot", welcomeMsg, false, false); // false = treat as new (save it)
    }
  }

  // Call load on startup
  loadChatHistory();

  /* ---------- Clear Chat Using Bootstrap Modal ---------- */
if (clearChatBtn) {

  // When user clicks Clear Chat button → open modal
  clearChatBtn.addEventListener("click", () => {
    const modal = new bootstrap.Modal(document.getElementById("clearChatModal"));
    modal.show();
  });

  // When user confirms inside modal
  const confirmBtn = document.getElementById("confirmClearChatBtn");
  confirmBtn.addEventListener("click", () => {

    // Perform clear action
    localStorage.removeItem(STORAGE_KEY);
    chatHistory = [];
    chatWindow.innerHTML = "";

    if (crisisBanner) crisisBanner.style.display = "none";

    const welcomeMsg =
      "Hello! I'm WellMind, your dedicated mental wellness assistant. How can I support you today?";

    addMessage("bot", welcomeMsg, false, false);

    // Close modal
    const modalEl = document.getElementById("clearChatModal");
    const modal = bootstrap.Modal.getInstance(modalEl);
    modal.hide();
  });
}


  /* -------------- Speech Recognition -------------- */
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null, isRecording = false;

  if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.addEventListener("result", (event) => {
      const transcript = event.results[0][0].transcript;
      userInput.value = transcript;
    });

    recognition.addEventListener("end", () => {
      isRecording = false;
      updateMicButton(false);
    });
  }

  function updateMicButton(active) {
    if (!micButton) return;
    micButton.classList.toggle("active", active);
    micButton.innerHTML = active
      ? '<i class="fas fa-stop"></i>'
      : '<i class="fas fa-microphone"></i>';
  }

  if (micButton) {
    micButton.innerHTML = '<i class="fas fa-microphone"></i>';
    micButton.addEventListener("click", () => {
      if (!recognition) return alert("Speech recognition not supported.");
      if (!isRecording) {
        recognition.start();
        isRecording = true;
        updateMicButton(true);
      } else {
        recognition.stop();
      }
    });
  }

  /* ------------------- TTS ------------------ */
  let ttsEnabled = true, preferredVoice = null, isSpeaking = false;

  function updateTtsToggleLabel(speaking) {
    if (!ttsToggle) return;
    if (!ttsEnabled) {
      ttsToggle.innerHTML = '<i class="fas fa-volume-mute me-1"></i>Voice Off';
      return;
    }
    ttsToggle.innerHTML = speaking
      ? '<i class="fas fa-volume-up me-1"></i>Speaking...'
      : '<i class="fas fa-volume-up me-1"></i>Voice On';
  }

  if ("speechSynthesis" in window) {
    function loadVoices() {
      const voices = window.speechSynthesis.getVoices();
      if (!voices.length) return;
      preferredVoice =
        voices.find(v => v.name.includes("Google UK English Female")) ||
        voices.find(v => v.lang.startsWith("en-IN")) ||
        voices[0];
    }
    loadVoices();
    window.speechSynthesis.addEventListener("voiceschanged", loadVoices);
  }

  function speak(text) {
    if (!ttsEnabled || !("speechSynthesis" in window)) return;
    const clean = stripHtml(text);
    if (!clean) return;

    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(clean);
    utter.lang = preferredVoice?.lang || "en-IN";
    if (preferredVoice) utter.voice = preferredVoice;
    utter.rate = 0.95;

    utter.onstart = () => { isSpeaking = true; updateTtsToggleLabel(true); };
    utter.onend = () => { isSpeaking = false; updateTtsToggleLabel(false); };

    window.speechSynthesis.speak(utter);
  }

  if (ttsToggle) {
    updateTtsToggleLabel(false);
    ttsToggle.addEventListener("click", () => {
      ttsEnabled = !ttsEnabled;
      if (!ttsEnabled) {
        window.speechSynthesis.cancel();
        isSpeaking = false;
      }
      updateTtsToggleLabel(false);
    });
  }

  /* ----------- SEND MESSAGE ----------- */
  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const raw = userInput.value.trim();
    if (!raw) return;

    if (startText) startText.style.display = "none";

    // Pass false for fromHistory (this is new)
    addMessage("user", raw, false, false);
    userInput.value = "";

    try {
      const res = await fetch("/chatbot_api", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: raw,
          history: chatHistory.slice(-10)
        })
      });
      const data = await res.json();
      if (data.reply) addMessage("bot", data.reply, true, false);
    } catch {
      addMessage("bot", "⚠️ Unable to connect. Please try again later.", false, false);
    }
  });
});