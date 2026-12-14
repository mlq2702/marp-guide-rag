
// Application elements
const authScreen = document.getElementById("auth-screen");
const chatScreen = document.getElementById("chat-screen");
const authForm = document.getElementById("auth-form");
const authTitle = document.getElementById("auth-title");
const authSubmit = document.getElementById("auth-submit");
const authToggle = document.getElementById("auth-toggle");
const authError = document.getElementById("auth-error");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const userEmail = document.getElementById("user-email");

let isRegistering = false;
let currentUser = null;
let currentConversationId = null;

// Send requests to the backend
async function apiRequest(path, method = "GET", body = null) {
    const options = {
        method: method,
        credentials: "include",
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (body !== null) {
        options.body = JSON.stringify(body);
    }

    const response = await fetch(path, options);
    const data = await response.json();

    if (!response.ok) {
        const message = typeof data.detail === "string"
            ? data.detail
            : "Request failed. Please try again.";

        const error = new Error(message);
        error.status = response.status;
        throw error;
    }

    return data;
}

// Switch between login and registration
authToggle.addEventListener("click", function () {
    isRegistering = !isRegistering;
    authError.textContent = "";
    passwordInput.value = "";

    if (isRegistering) {
        authTitle.textContent = "Create an account";
        authSubmit.textContent = "Register";
        authToggle.textContent = "Already have an account? Log in";
        passwordInput.minLength = 12;
        passwordInput.maxLength = 128;
        passwordInput.placeholder = "At least 12 characters";
        passwordInput.autocomplete = "new-password";
    } else {
        authTitle.textContent = "Welcome back";
        authSubmit.textContent = "Log in";
        authToggle.textContent = "Don't have an account? Register";
        passwordInput.removeAttribute("minlength");
        passwordInput.placeholder = "Enter your password";
        passwordInput.autocomplete = "current-password";
    }
});

// Display the authentication screen
function showAuth() {
    currentUser = null;
    currentConversationId = null;

    chatScreen.hidden = true;
    authScreen.hidden = false;

    userEmail.textContent = "";
    document.getElementById("conversation-list").replaceChildren();
    document.getElementById("chat-messages").replaceChildren();
    document.getElementById("message-input").value = "";
    document.getElementById("chat-error").textContent = "";

    authForm.reset();
    authError.textContent = "";
}

// Display the chat application
function showChat(user) {
    currentUser = user;
    userEmail.textContent = user.email;

    authScreen.hidden = true;
    chatScreen.hidden = false;

    authForm.reset();
    authError.textContent = "";

    startNewChat();
    loadConversations();
}

// Handle registration and login
authForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    authError.textContent = "";
    authSubmit.disabled = true;
    authToggle.disabled = true;

    const credentials = {
        email: emailInput.value.trim(),
        password: passwordInput.value
    };

    try {
        if (isRegistering) {
            authSubmit.textContent = "Creating account...";

            await apiRequest(
                "/auth/register",
                "POST",
                credentials
            );
        }

        authSubmit.textContent = "Logging in...";

        const user = await apiRequest(
            "/auth/login",
            "POST",
            credentials
        );

        showChat(user);

    } catch (error) {
        authError.textContent = error.message;

    } finally {
        authSubmit.disabled = false;
        authToggle.disabled = false;

        authSubmit.textContent = isRegistering
            ? "Register"
            : "Log in";
    }
});

// Log out
document.getElementById("logout-button")
    .addEventListener("click", async function () {
        try {
            await apiRequest("/auth/logout", "POST");
            showAuth();

        } catch (error) {
            document.getElementById("chat-error")
                .textContent = error.message;
        }
    });

// Check for an existing session
async function checkSession() {
    try {
        const user = await apiRequest("/auth/me");
        showChat(user);

    } catch (error) {
        if (error.status !== 401) {
            console.error("Session check failed:", error);
        }

        authScreen.hidden = false;
        chatScreen.hidden = true;
    }
}

// Responsive sidebar
const sidebar = document.getElementById("sidebar");
const sidebarOverlay = document.getElementById("sidebar-overlay");

function openSidebar() {
    sidebar.classList.add("open");
    sidebarOverlay.hidden = false;
}

function closeSidebar() {
    sidebar.classList.remove("open");
    sidebarOverlay.hidden = true;
}

document.getElementById("menu-button")
    .addEventListener("click", openSidebar);

document.getElementById("close-sidebar")
    .addEventListener("click", closeSidebar);

sidebarOverlay.addEventListener("click", closeSidebar);

// Initialise application

// Chat elements
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const chatError = document.getElementById("chat-error");
const conversationList = document.getElementById("conversation-list");
const newChatButton = document.getElementById("new-chat");

const welcomeMessage = document
    .getElementById("welcome-message").cloneNode(true);

let isSending = false;
let isLoadingConversation = false;

// Display a message
function addMessage(role, text, citations = []) {
    const welcome = document.getElementById("welcome-message");

    if (welcome) {
        welcome.remove();
    }

    const message = document.createElement("div");
    message.classList.add("message", role);

    const content = document.createElement("p");
    content.textContent = text;
    message.appendChild(content);

    // Display source citations
    if (citations.length > 0) {
        const sources = document.createElement("div");
        sources.className = "citations";

        citations.forEach(function (citation, index) {
            const link = document.createElement("a");
            link.className = "citation";

            link.textContent =
                `[${index + 1}] ${citation.title} · p. ${citation.page_number}`;

            try {
                const url = new URL(citation.url);

                if (url.protocol === "https:" ||
                    url.protocol === "http:") {

                    url.hash = `page=${citation.page_number}`;

                    link.href = url.href;
                    link.target = "_blank";
                    link.rel = "noopener noreferrer";
                }
            } catch {
                // Invalid URLs remain non-clickable
            }

            sources.appendChild(link);
        });

        message.appendChild(sources);
    }

    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    return message;
}

// Start a new conversation
function startNewChat() {
    if (isSending || isLoadingConversation) {
        return;
    }

    currentConversationId = null;

    chatMessages.replaceChildren(
        welcomeMessage.cloneNode(true)
    );

    messageInput.value = "";
    chatError.textContent = "";

    document.querySelectorAll(".conversation-item")
        .forEach(function (item) {
            item.classList.remove("active");
        });

    closeSidebar();
}

newChatButton.addEventListener("click", startNewChat);

// Handle API errors
function handleChatError(error) {
    if (error.status === 401) {
        showAuth();
        authError.textContent =
            "Your session has expired. Please log in again.";
    } else {
        chatError.textContent = error.message;
    }
}

// Load conversation history
async function loadConversations() {
    const user = currentUser;

    try {
        const data = await apiRequest("/conversations");

        if (currentUser !== user) {
            return;
        }

        conversationList.replaceChildren();

        data.conversations.forEach(function (conversation) {
            const button = document.createElement("button");

            button.className = "conversation-item";
            button.textContent = conversation.title;
            button.title = conversation.title;

            if (conversation.conversation_id ===
                currentConversationId) {
                button.classList.add("active");
            }

            button.addEventListener("click", function () {
                openConversation(conversation.conversation_id);
            });

            conversationList.appendChild(button);
        });

    } catch (error) {
        if (currentUser === user) {
            handleChatError(error);
        }
    }
}

// Open a saved conversation
async function openConversation(conversationId) {
    if (isSending || isLoadingConversation) {
        return;
    }

    const user = currentUser;
    isLoadingConversation = true;
    sendButton.disabled = true;
    chatError.textContent = "";

    try {
        const data = await apiRequest(
            `/conversations/${encodeURIComponent(conversationId)}`
        );

        if (currentUser !== user) {
            return;
        }

        currentConversationId = data.conversation_id;
        chatMessages.replaceChildren();

        data.messages.forEach(function (message) {
            addMessage("user", message.question);

            addMessage(
                "assistant",
                message.answer,
                message.citations || []
            );
        });

        closeSidebar();
        await loadConversations();

    } catch (error) {
        if (currentUser === user) {
            handleChatError(error);
        }

    } finally {
        isLoadingConversation = false;
        sendButton.disabled = false;
    }
}

// Send a question to the Chat service
async function sendMessage() {
    const question = messageInput.value.trim();

    if (!question || isSending ||
        isLoadingConversation || !currentUser) {
        return;
    }

    const user = currentUser;

    isSending = true;
    sendButton.disabled = true;
    newChatButton.disabled = true;
    chatError.textContent = "";

    const userMessage = addMessage("user", question);
    messageInput.value = "";

    const loadingMessage = addMessage(
        "assistant",
        "Searching academic regulations..."
    );

    loadingMessage.classList.add("loading");

    try {
        const data = await apiRequest("/chat", "POST", {
            message: question,
            conversation_id: currentConversationId
        });

        if (currentUser !== user) {
            return;
        }

        loadingMessage.remove();

        currentConversationId = data.conversation_id;

        addMessage(
            "assistant",
            data.answer,
            data.citations || []
        );

        await loadConversations();

    } catch (error) {
        loadingMessage.remove();

        if (currentUser === user) {
            userMessage.remove();
            messageInput.value = question;
            handleChatError(error);
        }

    } finally {
        isSending = false;
        sendButton.disabled = false;
        newChatButton.disabled = false;
    }
}

// Submit a question
chatForm.addEventListener("submit", function (event) {
    event.preventDefault();
    sendMessage();
});

// Enter sends a message
// Shift + Enter creates a new line
messageInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter" &&
        !event.shiftKey && !event.isComposing) {

        event.preventDefault();
        sendMessage();
    }
});

// Suggested questions
document.querySelectorAll(".suggestion")
    .forEach(function (button) {
        button.addEventListener("click", function () {
            if (!isSending && !isLoadingConversation) {
                messageInput.value = button.textContent.trim();
                sendMessage();
            }
        });
    });

// Initialise application
checkSession();

