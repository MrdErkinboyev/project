const messageList = document.getElementById('messageList');
const messageForm = document.getElementById('messageForm');
const messageInput = document.getElementById('messageInput');

let lastId = 0;
let inFlight = false;

function isNearBottom() {
  const threshold = 80;
  return messageList.scrollHeight - messageList.scrollTop - messageList.clientHeight < threshold;
}

function formatTime(iso) {
  try {
    const date = new Date(iso);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

function appendMessage(msg) {
  const wrapper = document.createElement('div');
  wrapper.className = 'message';

  const header = document.createElement('div');
  header.className = 'message-header';

  const userSpan = document.createElement('span');
  userSpan.className = 'message-user';
  userSpan.textContent = msg.username;

  const timeSpan = document.createElement('span');
  timeSpan.className = 'message-time';
  timeSpan.textContent = formatTime(msg.created_at);

  header.appendChild(userSpan);
  header.appendChild(timeSpan);

  const body = document.createElement('div');
  body.className = 'message-body';
  body.textContent = msg.content;

  wrapper.appendChild(header);
  wrapper.appendChild(body);
  messageList.appendChild(wrapper);
}

async function fetchMessages() {
  if (inFlight) return;
  inFlight = true;
  const shouldStick = isNearBottom();

  try {
    const res = await fetch(`/api/messages?after_id=${lastId}`);
    if (!res.ok) return;
    const data = await res.json();
    const messages = data.messages || [];
    for (const msg of messages) {
      appendMessage(msg);
      lastId = Math.max(lastId, msg.id);
    }
    if (messages.length && shouldStick) {
      messageList.scrollTop = messageList.scrollHeight;
    }
  } finally {
    inFlight = false;
  }
}

messageForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const content = messageInput.value.trim();
  if (!content) return;

  const res = await fetch('/api/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content }),
  });

  if (res.ok) {
    messageInput.value = '';
    await fetchMessages();
  }
});

fetchMessages();
setInterval(fetchMessages, 2000);
