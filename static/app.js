(() => {
  const tabsNode = document.getElementById("tabs");
  if (!tabsNode) return;

  const frame = document.getElementById("terminal-frame");
  const status = document.getElementById("status");
  const addButton = document.getElementById("add-tab");

  let tabs = [];
  let activeId = null;
  let maxTabs = 10;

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

  function selectTab(tabId) {
    activeId = tabId;
    showStatus("");
    render();
  }

  function render() {
    tabsNode.replaceChildren();

    tabs.forEach(tab => {
      const item = document.createElement("div");
      item.className = "tab-item" + (tab.id === activeId ? " selected" : "");

      const selectButton = document.createElement("button");
      selectButton.className = "tab";
      selectButton.type = "button";
      selectButton.textContent = tab.title;
      selectButton.title = "Click to switch • Double-click to rename";
      selectButton.setAttribute("aria-current", tab.id === activeId ? "page" : "false");
      selectButton.addEventListener("click", () => selectTab(tab.id));
      selectButton.addEventListener("dblclick", event => {
        event.preventDefault();
        renameTab(tab);
      });

      const closeButton = document.createElement("button");
      closeButton.className = "close-tab";
      closeButton.type = "button";
      closeButton.textContent = "×";
      closeButton.setAttribute("aria-label", "Close " + tab.title);
      closeButton.title = "Close terminal";
      closeButton.addEventListener("click", event => {
        event.stopPropagation();
        closeTab(tab.id);
      });

      item.append(selectButton, closeButton);
      tabsNode.appendChild(item);
    });

    const active = tabs.find(tab => tab.id === activeId);
    if (!active) {
      frame.hidden = true;
      frame.removeAttribute("src");
      delete frame.dataset.session;
      return;
    }

    frame.hidden = false;
    if (frame.dataset.session !== active.id) {
      frame.src = active.url;
      frame.dataset.session = active.id;
    }
  }

  async function renameTab(tab) {
    const nextTitle = window.prompt("Rename terminal:", tab.title);
    if (nextTitle === null) return;

    const title = nextTitle.trim();
    if (!title) {
      showStatus("Terminal name cannot be empty.");
      return;
    }

    try {
      const data = await api("/api/tabs/" + encodeURIComponent(tab.id), {
        method: "PATCH",
        body: JSON.stringify({ title })
      });
      tabs = tabs.map(item => item.id === tab.id ? data.tab : item);
      showStatus("");
      render();
    } catch (error) {
      showStatus(error.message);
    }
  }

  async function closeTab(tabId) {
    const closingIndex = tabs.findIndex(tab => tab.id === tabId);
    if (closingIndex < 0) return;

    try {
      const data = await api("/api/tabs/" + encodeURIComponent(tabId), { method: "DELETE" });
      tabs = tabs.filter(tab => tab.id !== tabId);

      if (data.replacement) {
        tabs = [data.replacement];
        activeId = data.replacement.id;
      } else if (activeId === tabId) {
        const nextIndex = Math.min(closingIndex, tabs.length - 1);
        activeId = tabs[nextIndex]?.id || null;
      }

      showStatus("");
      render();
    } catch (error) {
      showStatus(error.message);
    }
  }

  async function createTab() {
    if (tabs.length >= maxTabs) {
      showStatus("Maximum of " + maxTabs + " terminals reached.");
      return;
    }

    addButton.disabled = true;
    try {
      const data = await api("/api/tabs", {
        method: "POST",
        body: JSON.stringify({ title: "Terminal " + (tabs.length + 1) })
      });
      tabs.push(data.tab);
      activeId = data.tab.id;
      showStatus("");
      render();
    } catch (error) {
      showStatus(error.message);
    } finally {
      addButton.disabled = tabs.length >= maxTabs;
    }
  }

  async function refresh() {
    const data = await api("/api/tabs");
    tabs = Array.isArray(data.tabs) ? data.tabs : [];
    maxTabs = Number(data.max_tabs) || 10;

    if (!tabs.some(tab => tab.id === activeId)) {
      activeId = tabs[0]?.id || null;
    }

    render();
    addButton.disabled = tabs.length >= maxTabs;
  }

  addButton.addEventListener("click", createTab);
  refresh().catch(error => showStatus(error.message));
})();
