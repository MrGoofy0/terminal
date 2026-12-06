(() => {
  const tabsNode = document.getElementById("tabs");
  if (!tabsNode) return;

  const frame = document.getElementById("terminal-frame");
  const empty = document.getElementById("terminal-empty");
  const status = document.getElementById("status");
  const addButton = document.getElementById("add-tab");
  let tabs = [];
  let activeId = null;

  async function api(path, options = {}) {
    const response = await fetch(path, {
      credentials: "same-origin",
      ...options,
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": window.GT_CSRF_TOKEN,
        ...(options.headers || {})
      }
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Request failed");
    return data;
  }

  function showStatus(message) {
    status.textContent = message || "";
    status.hidden = !message;
  }

  function render() {
    tabsNode.replaceChildren();

    tabs.forEach(tab => {
      const button = document.createElement("button");
      button.className = "tab" + (tab.id === activeId ? " active" : "");
      button.type = "button";
      button.textContent = tab.title;
      button.setAttribute("aria-current", tab.id === activeId ? "page" : "false");
      button.addEventListener("click", () => {
        activeId = tab.id;
        render();
      });
      tabsNode.appendChild(button);
    });

    const active = tabs.find(tab => tab.id === activeId);
    if (!active) {
      frame.hidden = true;
      empty.hidden = false;
      return;
    }

    empty.hidden = true;
    frame.hidden = false;
    if (frame.dataset.session !== active.id) {
      frame.src = active.url;
      frame.dataset.session = active.id;
    }
  }

  async function refresh() {
    const data = await api("/api/tabs");
    tabs = data.tabs;
    if (!tabs.some(tab => tab.id === activeId)) {
      activeId = tabs.length ? tabs[0].id : null;
    }
    render();
  }

  addButton.addEventListener("click", async () => {
    addButton.disabled = true;
    try {
      const data = await api("/api/tabs", {
        method: "POST",
        body: JSON.stringify({ title: "Terminal" })
      });
      tabs.push(data.tab);
      activeId = data.tab.id;
      render();
      showStatus("");
    } catch (error) {
      showStatus(error.message);
    } finally {
      addButton.disabled = false;
    }
  });

  refresh().catch(error => showStatus(error.message));
})();
