(() => {
  const tabsNode = document.getElementById("tabs");
  if (!tabsNode) return;
  const frame = document.getElementById("terminal-frame");
  const empty = document.getElementById("terminal-empty");
  const activeName = document.getElementById("active-name");
  const status = document.getElementById("status");
  const addButton = document.getElementById("add-tab");
  const renameButton = document.getElementById("rename-tab");
  const closeButton = document.getElementById("close-tab");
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

  function showStatus(message) { status.textContent = message || ""; }

  function render() {
    tabsNode.replaceChildren();
    tabs.forEach(tab => {
      const button = document.createElement("button");
      button.className = "tab" + (tab.id === activeId ? " active" : "");
      button.type = "button";
      button.textContent = tab.title;
      button.addEventListener("click", () => { activeId = tab.id; render(); });
      tabsNode.appendChild(button);
    });
    const active = tabs.find(tab => tab.id === activeId);
    if (!active) {
      frame.hidden = true;
      empty.hidden = false;
      activeName.textContent = "No terminal";
      renameButton.disabled = true;
      closeButton.disabled = true;
      return;
    }
    frame.hidden = false;
    empty.hidden = true;
    activeName.textContent = active.title;
    renameButton.disabled = false;
    closeButton.disabled = false;
    if (frame.dataset.session !== active.id) {
      frame.src = active.url;
      frame.dataset.session = active.id;
    }
  }

  async function refresh() {
    const data = await api("/api/tabs");
    tabs = data.tabs;
    if (!tabs.some(tab => tab.id === activeId)) activeId = tabs.length ? tabs[0].id : null;
    render();
  }

  addButton.addEventListener("click", async () => {
    try {
      const data = await api("/api/tabs", { method: "POST", body: JSON.stringify({ title: "Terminal" }) });
      tabs.push(data.tab);
      activeId = data.tab.id;
      render();
      showStatus("");
    } catch (error) { showStatus(error.message); }
  });

  renameButton.addEventListener("click", async () => {
    const current = tabs.find(tab => tab.id === activeId);
    if (!current) return;
    const title = prompt("New tab name:", current.title);
    if (title === null || !title.trim()) return;
    try {
      const data = await api("/api/tabs/" + encodeURIComponent(activeId), {
        method: "PATCH", body: JSON.stringify({ title: title.trim() })
      });
      tabs = tabs.map(tab => tab.id === activeId ? data.tab : tab);
      render();
    } catch (error) { showStatus(error.message); }
  });

  closeButton.addEventListener("click", async () => {
    const current = tabs.find(tab => tab.id === activeId);
    if (!current || !confirm("Close " + current.title + "? Its running shell will end.")) return;
    try {
      await api("/api/tabs/" + encodeURIComponent(activeId), { method: "DELETE" });
      tabs = tabs.filter(tab => tab.id !== activeId);
      activeId = tabs.length ? tabs[0].id : null;
      frame.dataset.session = "";
      render();
    } catch (error) { showStatus(error.message); }
  });

  refresh().catch(error => showStatus(error.message));
})();
