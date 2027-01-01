const columns = document.querySelectorAll(".column");
const errorBox = document.getElementById("error");
let dragged = null;

function updateCounts() {
  columns.forEach((column) => {
    column.querySelector(".count").textContent = column.querySelectorAll(".card").length;
  });
}

function setPill(card, select) {
  card.querySelector(".pill").textContent = select.selectedOptions[0].text;
}

async function moveCard(card, column) {
  const oldList = card.parentElement;
  const select = card.querySelector("select");
  const oldStatus = select.value;
  const status = column.dataset.status;
  if (oldList.closest(".column") === column) return;

  select.value = status;
  setPill(card, select);
  column.querySelector(".cards").prepend(card);
  updateCounts();
  errorBox.hidden = true;

  try {
    const form = card.querySelector(".status-form");
    const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
    // An expired login answers with a redirect to the login page, so check for it
    if (!response.ok || response.url.includes("/accounts/login/")) throw new Error();
  } catch {
    select.value = oldStatus;
    setPill(card, select);
    oldList.prepend(card);
    updateCounts();
    errorBox.textContent = "The change was not saved. Reload the page and try again.";
    errorBox.hidden = false;
  }
}

document.querySelectorAll(".card").forEach((card) => {
  card.addEventListener("dragstart", (event) => {
    dragged = card;
    event.dataTransfer.setData("text/plain", "");
    card.classList.add("dragging");
  });
  card.addEventListener("dragend", () => {
    card.classList.remove("dragging");
    dragged = null;
  });
  card.querySelector("select").addEventListener("change", (event) => {
    const select = event.target;
    const target = document.querySelector(`.column[data-status="${select.value}"]`);
    select.value = card.closest(".column").dataset.status;
    card.querySelector("details").open = false;
    moveCard(card, target);
  });
});

columns.forEach((column) => {
  column.addEventListener("dragover", (event) => {
    if (!dragged) return;
    event.preventDefault();
    column.classList.add("over");
  });
  column.addEventListener("dragleave", (event) => {
    if (!column.contains(event.relatedTarget)) column.classList.remove("over");
  });
  column.addEventListener("drop", (event) => {
    event.preventDefault();
    column.classList.remove("over");
    if (dragged) moveCard(dragged, column);
  });
});

updateCounts();

const dialog = document.getElementById("new-task");
if (dialog) {
  document.querySelectorAll("[data-new]").forEach((button) => {
    button.addEventListener("click", () => {
      dialog.querySelector("select").value = button.dataset.new;
      dialog.showModal();
    });
  });
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  if (dialog.hasAttribute("data-open")) dialog.showModal();
}

document.getElementById("search")?.addEventListener("input", (event) => {
  const text = event.target.value.trim().toLowerCase();
  document.querySelectorAll(".card").forEach((card) => {
    card.hidden = !card.querySelector(".title").textContent.toLowerCase().includes(text);
  });
});

document.querySelectorAll("[data-view]").forEach((button) => {
  button.addEventListener("click", () => {
    document.getElementById("board").classList.toggle("list", button.dataset.view === "list");
    document.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("on", b === button));
  });
});

document.querySelectorAll("[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!confirm(form.dataset.confirm)) event.preventDefault();
  });
});

document.addEventListener("click", (event) => {
  document.querySelectorAll("details[open]").forEach((menu) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
});

const notificationToast = document.getElementById("notification-toast");
const notificationButton = document.getElementById("notification-button");
if (notificationToast && notificationButton) {
  const notificationPanel = document.getElementById("notification-panel");
  const notificationList = document.getElementById("notification-list");
  const notificationCount = document.getElementById("notification-count");
  const notificationError = document.getElementById("notification-error");
  const notificationsUrl = notificationButton.dataset.listUrl;
  const markReadUrl = notificationButton.dataset.readUrl;
  const csrfToken = document.querySelector(".logout [name=csrfmiddlewaretoken]")?.value;
  let notifications = [];
  let unreadCount = 0;
  let hideTimer;

  function renderNotifications() {
    notificationList.replaceChildren();
    if (notifications.length === 0) {
      const empty = document.createElement("li");
      empty.className = "notification-empty";
      empty.textContent = "No notifications yet.";
      notificationList.append(empty);
      return;
    }

    notifications.forEach((notification) => {
      const item = document.createElement("li");
      item.className = notification.is_read ? "notification-item" : "notification-item unread";
      item.textContent = notification.message;
      if (notification.created_at) {
        const time = document.createElement("time");
        time.textContent = notification.created_at;
        item.append(time);
      }
      notificationList.append(item);
    });
  }

  function renderUnreadCount() {
    notificationCount.textContent = unreadCount > 99 ? "99+" : String(unreadCount);
    notificationCount.hidden = unreadCount === 0;
  }

  function showNotificationError() {
    notificationError.textContent = "Notifications couldn't be loaded. Please try again.";
    notificationError.hidden = false;
  }

  function showNotificationToast(message) {
    notificationToast.textContent = message;
    notificationToast.hidden = false;
    window.clearTimeout(hideTimer);
    hideTimer = window.setTimeout(() => {
      notificationToast.hidden = true;
    }, 6000);
  }

  async function loadNotifications(announceNew = false) {
    const response = await fetch(notificationsUrl, { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Unable to load notifications");
    const data = await response.json();
    const knownIds = new Set(notifications.map((notification) => notification.id));
    const newNotifications = data.notifications.filter(
      (notification) => !knownIds.has(notification.id),
    );
    notifications = data.notifications;
    unreadCount = data.unread_count;
    notificationError.hidden = true;
    renderNotifications();
    renderUnreadCount();

    if (announceNew && newNotifications.length && notificationPanel.hidden) {
      showNotificationToast(newNotifications[0].message);
    }
  }

  async function markNotificationsRead() {
    const response = await fetch(markReadUrl, {
      method: "POST",
      headers: { "X-CSRFToken": csrfToken },
    });
    if (!response.ok) throw new Error("Unable to mark notifications as read");
    unreadCount = 0;
    notificationError.hidden = true;
    notifications = notifications.map((notification) => ({ ...notification, is_read: true }));
    renderNotifications();
    renderUnreadCount();
  }

  function connectNotifications() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${protocol}//${window.location.host}/ws/notifications/`);

    socket.addEventListener("message", (event) => {
      const notification = JSON.parse(event.data);
      if (!notifications.some((existing) => existing.id === notification.id)) {
        notifications.unshift(notification);
        notifications = notifications.slice(0, 20);
        unreadCount += 1;
        renderNotifications();
        renderUnreadCount();
      }
      showNotificationToast(notification.message);
    });

    socket.addEventListener("close", () => {
      window.setTimeout(connectNotifications, 3000);
    });
  }

  notificationButton.addEventListener("click", async () => {
    const shouldOpen = notificationPanel.hidden;
    notificationPanel.hidden = !shouldOpen;
    notificationButton.setAttribute("aria-expanded", String(shouldOpen));
    if (shouldOpen && unreadCount > 0) {
      try {
        await markNotificationsRead();
      } catch {
        showNotificationError();
      }
    }
  });

  document.getElementById("notification-close").addEventListener("click", () => {
    notificationPanel.hidden = true;
    notificationButton.setAttribute("aria-expanded", "false");
  });

  document.addEventListener("click", (event) => {
    if (!notificationPanel.contains(event.target) && !notificationButton.contains(event.target)) {
      notificationPanel.hidden = true;
      notificationButton.setAttribute("aria-expanded", "false");
    }
  });

  loadNotifications()
    .catch(showNotificationError)
    .finally(connectNotifications);
  window.setInterval(() => {
    loadNotifications(true).catch(showNotificationError);
  }, 15000);
}