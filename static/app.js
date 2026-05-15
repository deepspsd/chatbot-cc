/* ═══════════════════════════════════════════════════════════
   NexusAI — Frontend JavaScript
   ═══════════════════════════════════════════════════════════ */

const API_BASE = window.location.origin;

// ─── State ──────────────────────────────────────────────────
let currentConversationId = null;
let isLoading = false;

// ─── DOM Elements ───────────────────────────────────────────
const sidebar = document.getElementById('sidebar');
const sidebarToggle = document.getElementById('sidebarToggle');
const sidebarClose = document.getElementById('sidebarClose');
const newChatBtn = document.getElementById('newChatBtn');
const conversationsList = document.getElementById('conversationsList');
const chatArea = document.getElementById('chatArea');
const welcomeScreen = document.getElementById('welcomeScreen');
const messagesContainer = document.getElementById('messagesContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const chatTitle = document.getElementById('chatTitle');

// ─── Markdown Config ────────────────────────────────────────
marked.setOptions({
    highlight: function (code, lang) {
        if (lang && hljs.getLanguage(lang)) {
            return hljs.highlight(code, { language: lang }).value;
        }
        return hljs.highlightAuto(code).value;
    },
    breaks: true,
    gfm: true,
});

// ─── Sidebar Toggle ─────────────────────────────────────────
sidebarToggle.addEventListener('click', () => {
    sidebar.classList.toggle('hidden');
    sidebar.classList.toggle('visible');
});

sidebarClose.addEventListener('click', () => {
    sidebar.classList.add('hidden');
    sidebar.classList.remove('visible');
});

// ─── Input Handling ─────────────────────────────────────────
messageInput.addEventListener('input', () => {
    // Auto-resize textarea
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 150) + 'px';

    // Enable/disable send button
    sendBtn.disabled = messageInput.value.trim() === '' || isLoading;
});

messageInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (!sendBtn.disabled) {
            sendMessage();
        }
    }
});

sendBtn.addEventListener('click', sendMessage);
newChatBtn.addEventListener('click', startNewChat);

// ─── Core Functions ─────────────────────────────────────────

function startNewChat() {
    currentConversationId = null;
    chatTitle.textContent = 'New Chat';
    messagesContainer.innerHTML = '';
    welcomeScreen.classList.remove('hidden');
    messageInput.value = '';
    messageInput.style.height = 'auto';
    sendBtn.disabled = true;

    // Remove active state from sidebar
    document.querySelectorAll('.conversation-item').forEach(el => {
        el.classList.remove('active');
    });

    // Close sidebar on mobile
    if (window.innerWidth <= 768) {
        sidebar.classList.add('hidden');
        sidebar.classList.remove('visible');
    }
}

function useSuggestion(text) {
    messageInput.value = text;
    messageInput.dispatchEvent(new Event('input'));
    sendMessage();
}

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || isLoading) return;

    // Hide welcome screen
    welcomeScreen.classList.add('hidden');

    // Clear input
    messageInput.value = '';
    messageInput.style.height = 'auto';
    sendBtn.disabled = true;
    isLoading = true;

    // Show user message
    appendMessage('user', message);

    // Show typing indicator
    const typingId = showTypingIndicator();

    try {
        const response = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: message,
                conversation_id: currentConversationId,
            }),
        });

        const data = await response.json();

        if (response.ok) {
            // Remove typing indicator
            removeTypingIndicator(typingId);

            // Update state
            currentConversationId = data.conversation_id;
            chatTitle.textContent = data.title || 'Chat';

            // Show AI response
            appendMessage('assistant', data.response);

            // Refresh sidebar
            loadConversations();
        } else {
            removeTypingIndicator(typingId);
            appendMessage('assistant', `⚠️ Error: ${data.error || 'Something went wrong.'}`);
        }
    } catch (error) {
        removeTypingIndicator(typingId);
        appendMessage('assistant', `⚠️ Network error: Could not reach the server. Make sure the backend is running.`);
    }

    isLoading = false;
    sendBtn.disabled = messageInput.value.trim() === '';
}

function appendMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatarLabel = role === 'user' ? 'You' : 'AI';
    const avatarContent = role === 'user' ? 'U' : '✦';
    const roleLabel = role === 'user' ? 'You' : 'NexusAI';

    // Render markdown for assistant messages, plain text for user
    let renderedContent;
    if (role === 'assistant') {
        renderedContent = marked.parse(content);
    } else {
        renderedContent = escapeHtml(content).replace(/\n/g, '<br>');
    }

    messageDiv.innerHTML = `
        <div class="message-avatar" title="${avatarLabel}">${avatarContent}</div>
        <div class="message-content">
            <div class="message-role">${roleLabel}</div>
            <div class="message-text">${renderedContent}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);

    // Highlight code blocks in assistant messages
    if (role === 'assistant') {
        messageDiv.querySelectorAll('pre code').forEach((block) => {
            hljs.highlightElement(block);
        });
    }

    // Scroll to bottom
    scrollToBottom();
}

function showTypingIndicator() {
    const id = 'typing-' + Date.now();
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message assistant';
    typingDiv.id = id;
    typingDiv.innerHTML = `
        <div class="message-avatar" title="AI">✦</div>
        <div class="message-content">
            <div class="message-role">NexusAI</div>
            <div class="typing-indicator">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    messagesContainer.appendChild(typingDiv);
    scrollToBottom();
    return id;
}

function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function scrollToBottom() {
    chatArea.scrollTop = chatArea.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ─── Conversation Management ────────────────────────────────

async function loadConversations() {
    try {
        const response = await fetch(`${API_BASE}/api/conversations`);
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const contentType = response.headers.get('content-type');
        if (!contentType || !contentType.includes('application/json')) {
            const text = await response.text();
            console.error('Expected JSON but got:', text.substring(0, 200));
            throw new Error('Server returned non-JSON response');
        }
        
        const data = await response.json();

        if (data.conversations) {
            renderConversationList(data.conversations);
        }
    } catch (error) {
        console.error('Failed to load conversations:', error);
    }
}

function renderConversationList(conversations) {
    // Keep the label
    const label = conversationsList.querySelector('.conversations-label');
    conversationsList.innerHTML = '';
    if (label) conversationsList.appendChild(label);
    else {
        const newLabel = document.createElement('div');
        newLabel.className = 'conversations-label';
        newLabel.textContent = 'Recent Conversations';
        conversationsList.appendChild(newLabel);
    }

    if (conversations.length === 0) {
        const empty = document.createElement('div');
        empty.style.cssText = 'padding: 16px 12px; font-size: 13px; color: var(--text-muted); text-align: center;';
        empty.textContent = 'No conversations yet';
        conversationsList.appendChild(empty);
        return;
    }

    conversations.forEach((conv) => {
        const item = document.createElement('div');
        item.className = 'conversation-item';
        if (conv.conversation_id === currentConversationId) {
            item.classList.add('active');
        }

        item.innerHTML = `
            <span class="conv-title" title="${escapeHtml(conv.title || 'Untitled')}">${escapeHtml(conv.title || 'Untitled')}</span>
            <button class="conv-delete" title="Delete conversation" onclick="event.stopPropagation(); deleteConversation('${conv.conversation_id}')">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                </svg>
            </button>
        `;

        item.addEventListener('click', () => loadConversation(conv.conversation_id));
        conversationsList.appendChild(item);
    });
}

async function loadConversation(conversationId) {
    try {
        const response = await fetch(`${API_BASE}/api/conversations/${conversationId}`);
        const data = await response.json();

        if (response.ok) {
            currentConversationId = conversationId;
            chatTitle.textContent = data.title || 'Chat';
            welcomeScreen.classList.add('hidden');
            messagesContainer.innerHTML = '';

            // Render all messages
            if (data.messages) {
                data.messages.forEach((msg) => {
                    appendMessage(msg.role, msg.content);
                });
            }

            // Update active state in sidebar
            document.querySelectorAll('.conversation-item').forEach(el => {
                el.classList.remove('active');
            });
            // Find and activate the clicked item
            const items = conversationsList.querySelectorAll('.conversation-item');
            items.forEach(item => {
                if (item.querySelector('.conv-title')?.textContent === (data.title || 'Untitled')) {
                    item.classList.add('active');
                }
            });

            // Close sidebar on mobile
            if (window.innerWidth <= 768) {
                sidebar.classList.add('hidden');
                sidebar.classList.remove('visible');
            }
        }
    } catch (error) {
        console.error('Failed to load conversation:', error);
    }
}

async function deleteConversation(conversationId) {
    if (!confirm('Delete this conversation?')) return;

    try {
        await fetch(`${API_BASE}/api/conversations/${conversationId}`, {
            method: 'DELETE',
        });

        // If we deleted the current conversation, start a new chat
        if (conversationId === currentConversationId) {
            startNewChat();
        }

        loadConversations();
    } catch (error) {
        console.error('Failed to delete conversation:', error);
    }
}

// ─── Initialize ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadConversations();
    messageInput.focus();
});
