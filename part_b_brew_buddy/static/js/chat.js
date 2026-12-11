document.addEventListener("DOMContentLoaded", () => {
  const messagesEl = document.getElementById("chat-messages");
  const formEl = document.getElementById("chat-form");
  const inputEl = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  const clearBtn = document.getElementById("clear-chat-btn");
  const errorBanner = document.getElementById("error-banner");
  const chips = document.querySelectorAll(".prompt-chip");

  let history = [];
  let isSending = false;

  const WELCOME_TEXT =
    "Hi there! I'm Brew Buddy, your Daily Brew coffee assistant.\n" +
    "Ask me about cold brew preparation, storage, caffeine, offers, or your order status — or tap a quick topic above!";

  function formatTime() {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function showError(msg) {
    errorBanner.textContent = msg;
    errorBanner.classList.remove("hidden");
  }

  function clearError() {
    errorBanner.textContent = "";
    errorBanner.classList.add("hidden");
  }

  function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function formatMetaLabel(metadata) {
    if (!metadata) return "";
    if (metadata.cache_hit) return "Cached • 0 tokens";
    if (metadata.llm_skipped) return `Instant • 0 tokens`;
    const kb = (metadata.retrieved_kb_ids || []).join(", ");
    const kbPart = kb ? `KB: ${kb} • ` : "";
    return `${kbPart}${metadata.input_tokens + metadata.output_tokens} tokens • ${metadata.latency_s}s`;
  }

  function appendMessage(role, text, metadata = null) {
    const row = document.createElement("div");
    row.className = `msg-row ${role}`;

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";
    bubble.textContent = text;
    row.appendChild(bubble);

    const meta = document.createElement("div");
    meta.className = "msg-meta";

    const timeSpan = document.createElement("span");
    timeSpan.textContent = formatTime();
    meta.appendChild(timeSpan);

    const metaLabel = formatMetaLabel(metadata);
    if (role === "assistant" && metaLabel) {
      const pill = document.createElement("span");
      pill.className = "meta-pill";
      pill.textContent = metaLabel;
      meta.appendChild(pill);
    }

    row.appendChild(meta);
    messagesEl.appendChild(row);
    scrollToBottom();
  }

  function showTypingIndicator() {
    const row = document.createElement("div");
    row.id = "typing-indicator";
    row.className = "msg-row assistant";
    row.innerHTML =
      '<div class="msg-bubble"><div class="typing-dots"><span></span><span></span><span></span></div></div>';
    messagesEl.appendChild(row);
    scrollToBottom();
  }

  function removeTypingIndicator() {
    const el = document.getElementById("typing-indicator");
    if (el) el.remove();
  }

  function resetChat() {
    history = [];
    messagesEl.innerHTML = "";
    clearError();
    appendMessage("assistant", WELCOME_TEXT);
    inputEl.focus();
  }

  async function sendMessage(rawText) {
    const text = rawText.trim();
    if (!text) {
      showError("Please type a message or pick a suggested topic.");
      return;
    }
    if (isSending) return;

    clearError();
    isSending = true;
    sendBtn.disabled = true;
    inputEl.value = "";

    appendMessage("user", text);
    showTypingIndicator();

    try {
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history: history.slice(-4) }),
      });
      const data = await resp.json();
      removeTypingIndicator();

      if (!resp.ok) {
        showError(data.error || "Something went wrong. Please try again.");
      } else {
        appendMessage("assistant", data.reply, data.metadata);
        history.push({ role: "user", content: text });
        history.push({ role: "assistant", content: data.reply });
        if (history.length > 8) {
          history = history.slice(-8);
        }
      }
    } catch (err) {
      removeTypingIndicator();
      showError("Unable to reach Brew Buddy server. Please check if it is running.");
    } finally {
      isSending = false;
      sendBtn.disabled = false;
      inputEl.focus();
    }
  }

  formEl.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(inputEl.value);
  });

  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      const prompt = chip.getAttribute("data-prompt");
      if (prompt) sendMessage(prompt);
    });
  });

  clearBtn.addEventListener("click", resetChat);

  resetChat();
});
