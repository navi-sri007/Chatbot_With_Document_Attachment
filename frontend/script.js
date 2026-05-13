// API URL
const API_URL = "http://localhost:5000/api";

// Generate OR retrieve persistent session ID
let sessionId = localStorage.getItem("chat_session_id");
if (!sessionId) {
  sessionId =
    "session_" + Date.now() + "_" + Math.random().toString(36).substr(2, 9);
  localStorage.setItem("chat_session_id", sessionId);
}

console.log("Session ID:", sessionId); // Debug - check if same on refresh

// Helper function for ALL API calls
async function apiCall(endpoint, options = {}) {
  const headers = {
    "X-Session-ID": sessionId, // CRITICAL: Send session with EVERY request
    ...options.headers,
  };

  // Don't set Content-Type for FormData (browser handles it)
  if (options.body && options.body instanceof FormData) {
    delete headers["Content-Type"];
  } else if (options.body && typeof options.body === "object") {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.body);
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers: headers,
    credentials: "include",
  });

  return response;
}

// Function to add message to chat
function addMessage(text, isUser = false) {
  const messagesDiv = document.getElementById("messages");
  const messageDiv = document.createElement("div");
  messageDiv.className = `message ${isUser ? "user" : "bot"}`;

  const strong = document.createElement("strong");
  strong.textContent = isUser ? "You:" : "Bot:";

  const textNode = document.createTextNode(` ${text}`);

  messageDiv.appendChild(strong);
  messageDiv.appendChild(textNode);

  messagesDiv.appendChild(messageDiv);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

// Loading indicator
function showLoading() {
  const messagesDiv = document.getElementById("messages");
  const loadingDiv = document.createElement("div");
  loadingDiv.className = "message bot";
  loadingDiv.id = "loading";
  loadingDiv.innerHTML = "<strong>Bot:</strong> Thinking...";
  messagesDiv.appendChild(loadingDiv);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeLoading() {
  const loading = document.getElementById("loading");
  if (loading) loading.remove();
}

// Send chat message
async function sendMessage() {
  const userInput = document.getElementById("userInput");
  const message = userInput.value.trim();
  if (!message) return;

  addMessage(message, true);
  userInput.value = "";
  showLoading();

  try {
    const response = await apiCall("/chat", {
      method: "POST",
      body: { message: message },
    });

    const data = await response.json();
    removeLoading();

    if (data.response) {
      addMessage(data.response);
    } else if (data.error) {
      addMessage(`Error: ${data.error}`);
    }
  } catch (error) {
    removeLoading();
    addMessage(`Connection error: ${error.message}`);
    console.error("Error:", error);
  }
}

// Upload document
async function uploadDocument() {
  const fileInput = document.getElementById("fileInput");
  const docQuestion = document.getElementById("docQuestion");
  const file = fileInput.files[0];

  if (!file) {
    addMessage("Please select a file to upload");
    return;
  }

  const question = docQuestion.value.trim();
  const formData = new FormData();
  formData.append("file", file);
  if (question) {
    formData.append("question", question);
  }

  addMessage(
    `Uploading: ${file.name}${question ? ` with question: "${question}"` : ""}`,
    true,
  );
  showLoading();

  try {
    const response = await apiCall("/upload", {
      method: "POST",
      body: formData,
    });

    const data = await response.json();
    removeLoading();

    if (data.message) {
      addMessage(data.message);
    }
    if (data.answer) {
      addMessage(data.answer);
    }
    if (data.document_text && !data.answer) {
      addMessage(
        `Document preview: ${data.document_text.substring(0, 200)}...`,
      );
    }

    // Clear inputs
    fileInput.value = "";
    docQuestion.value = "";
  } catch (error) {
    removeLoading();
    addMessage(`Upload error: ${error.message}`);
    console.error("Error:", error);
  }
}

// Add debug button to check session
function addDebugButton() {
  const debugBtn = document.createElement("button");
  debugBtn.textContent = "🔍 Session Info";
  debugBtn.style.marginLeft = "10px";
  debugBtn.onclick = async () => {
    const response = await apiCall("/session-info", { method: "GET" });
    const data = await response.json();
    addMessage(`Session Info: ${JSON.stringify(data, null, 2)}`);
  };
  document.querySelector(".chat-container").appendChild(debugBtn);
}

// Event listeners
document.addEventListener("DOMContentLoaded", () => {
  const sendBtn = document.getElementById("sendBtn");
  const uploadBtn = document.getElementById("uploadBtn");
  const userInput = document.getElementById("userInput");
  const docQuestion = document.getElementById("docQuestion");

  sendBtn.addEventListener("click", sendMessage);
  uploadBtn.addEventListener("click", uploadDocument);
  userInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") sendMessage();
  });
  docQuestion.addEventListener("keypress", (e) => {
    if (e.key === "Enter") uploadDocument();
  });

  addDebugButton();

  console.log("Frontend ready with session ID:", sessionId);
});
