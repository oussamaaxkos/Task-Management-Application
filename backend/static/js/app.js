const list = document.getElementById("messages");
const chatForm = document.getElementById("chat-form");
const chatError = document.getElementById("chat-error");
let loading = false;

const lastId = () => list.lastElementChild?.dataset.id || 0;

function addMessage(message) {
  const bubble = document.createElement("div");
  bubble.className = "bubble" + (message.author === list.dataset.me ? " mine" : "");
  bubble.dataset.id = message.id;
  const meta = document.createElement("small");
  meta.textContent = `${message.author} · ${message.time}`;
  const text = document.createElement("p");
  text.textContent = message.text; // textContent: a message can never run as code
  bubble.append(meta, text);
  list.append(bubble);
}

async function loadNew() {
  if (loading) return;
  loading = true;
  try {
    const response = await fetch(`${list.dataset.url}?after=${lastId()}`);
    if (!response.ok || response.url.includes("/accounts/login/")) throw new Error();
    const data = await response.json();
    if (data.messages.length) {
      data.messages.forEach(addMessage);
      list.scrollTop = list.scrollHeight;
    }
    chatError.hidden = true;
  } catch {
    chatError.textContent = "Connection problem. Reload the page if it continues.";
    chatError.hidden = false;
  } finally {
    loading = false;
  }
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = chatForm.elements.text;
  const body = new FormData(chatForm);
  if (!input.value.trim()) return;
  input.value = "";
  try {
    const response = await fetch(location.href, { method: "POST", body });
    if (!response.ok || response.url.includes("/accounts/login/")) throw new Error();
    await loadNew();
  } catch {
    input.value = body.get("text");
    chatError.textContent = "Your message was not sent.";
    chatError.hidden = false;
  }
});

list.scrollTop = list.scrollHeight;
setInterval(() => { if (!document.hidden) loadNew(); }, 3000);
