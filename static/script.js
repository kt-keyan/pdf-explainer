const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const statusCard = document.getElementById('status-card');
const filenameDisplay = document.getElementById('filename-display');
const chunkDisplay = document.getElementById('chunk-display');
const chatHistory = document.getElementById('chat-history');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const typingIndicator = document.getElementById('typing-indicator');

// --- Drag & Drop Handling ---
dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('dragover');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
        uploadFile(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener('change', () => {
    if (fileInput.files.length) {
        uploadFile(fileInput.files[0]);
    }
});

// Setup Remove Button
const removeBtn = document.createElement('button');
removeBtn.className = 'remove-btn hidden';
removeBtn.textContent = 'Remove / Clear PDF';
// Basic inline styles for simplicity, better in CSS but this ensures visibility
removeBtn.style.marginTop = '15px';
removeBtn.style.width = '100%';
removeBtn.style.padding = '8px';
removeBtn.style.backgroundColor = '#ef4444';
removeBtn.style.color = 'white';
removeBtn.style.border = 'none';
removeBtn.style.borderRadius = '6px';
removeBtn.style.cursor = 'pointer';
removeBtn.style.fontWeight = '500';

// Append to status card
statusCard.appendChild(removeBtn);

removeBtn.addEventListener('click', async () => {
    if (!confirm('Are you sure you want to remove the current document? Chat history will be cleared.')) return;

    try {
        const response = await fetch('/api/document', { method: 'DELETE' });
        if (response.ok) {
            resetUI();
        } else {
            alert('Failed to remove document.');
        }
    } catch (e) {
        console.error(e);
        alert('Error removing document.');
    }
});

function resetUI() {
    statusCard.classList.add('hidden');
    removeBtn.classList.add('hidden');

    // Reset inputs
    fileInput.value = '';

    // Reset Drop Zone
    dropZone.style.opacity = '1';
    dropZone.style.pointerEvents = 'auto';

    // Reset Chat
    chatHistory.innerHTML = '';
    addSystemMessage("Hello! Upload a PDF to the left to get started. I can answer specific questions based on its content.");
    userInput.disabled = true;
    sendBtn.disabled = true;
}

async function uploadFile(file) {
    if (file.type !== 'application/pdf') {
        alert('Please upload a PDF file.');
        return;
    }

    // UI Update
    statusCard.classList.remove('hidden');
    filenameDisplay.textContent = file.name;
    chunkDisplay.textContent = "Uploading & Indexing...";
    chunkDisplay.style.color = "#94a3b8"; // reset color
    dropZone.style.opacity = '0.5';
    dropZone.style.pointerEvents = 'none';
    removeBtn.classList.add('hidden'); // Hide until done

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error('Upload failed');

        const data = await response.json();
        chunkDisplay.textContent = `Ready - ${data.chunks_processed} chunks indexed`;
        chunkDisplay.style.color = "#4ade80"; // success green

        // Show remove button
        removeBtn.classList.remove('hidden');

        // Enable Chat
        userInput.disabled = false;
        sendBtn.disabled = false;
        userInput.focus();

        // Clear previous generic welcome if needed, or just append
        chatHistory.innerHTML = '';
        addSystemMessage(`I've processed <b>${file.name}</b>. Ask me anything about it!`);

    } catch (error) {
        chunkDisplay.textContent = "Error processing file";
        chunkDisplay.style.color = "#ef4444";
        console.error(error);
        dropZone.style.opacity = '1';
        dropZone.style.pointerEvents = 'auto';
    }
}

// --- Chat Handling ---
sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    // Add User Message
    addMessage(text, 'user');
    userInput.value = '';
    userInput.disabled = true;
    sendBtn.disabled = true;
    typingIndicator.classList.remove('hidden');

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: text })
        });

        const data = await response.json();

        // Format sources
        let sourceHtml = '';
        if (data.sources && data.sources.length > 0) {
            const uniquePages = [...new Set(data.sources.map(s => s.page))];
            sourceHtml = `<span class="source-tag">Sources: Page ${uniquePages.join(', ')}</span>`;
        }

        addMessage(marked.parse(data.answer) + sourceHtml, 'bot', true);

    } catch (error) {
        addMessage("Sorry, something went wrong processing your request.", 'bot');
        console.error(error);
    } finally {
        userInput.disabled = false;
        sendBtn.disabled = false;
        userInput.focus();
        typingIndicator.classList.add('hidden');
    }
}

function addMessage(content, type, isHtml = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;

    // Avatar
    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.textContent = type === 'user' ? '👤' : '🤖';

    // Content
    const contentDiv = document.createElement('div');
    contentDiv.className = 'content';
    if (isHtml) {
        contentDiv.innerHTML = content;
    } else {
        contentDiv.textContent = content;
    }

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);

    chatHistory.appendChild(messageDiv);
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

function addSystemMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message system-welcome'; // Reusing style
    messageDiv.innerHTML = `
        <div class="avatar">🤖</div>
        <div class="content"><p>${text}</p></div>
    `;
    chatHistory.appendChild(messageDiv);
    chatHistory.scrollTop = chatHistory.scrollHeight;
}
