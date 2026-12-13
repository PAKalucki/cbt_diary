(() => {
  const lock = document.querySelector("#lock");
  if (!lock) return;
  const token = lock.elements.csrfmiddlewaretoken.value;
  const warning = document.querySelector("#warning");
  const channel =
    "BroadcastChannel" in window ? new BroadcastChannel("diary-lock") : null;
  let deadline = Date.now() + 900000;
  let locked = false;
  function mask() {
    document.body.classList.add("masked");
  }
  function finish() {
    locked = true;
    document.dispatchEvent(new Event("closing"));
    document.body.replaceChildren();
    location.replace("/odblokuj/");
  }
  channel?.addEventListener("message", finish);
  async function closeSession() {
    if (locked) return;
    locked = true;
    mask();
    document.dispatchEvent(new Event("closing"));
    try {
      // Wait until the session has been revoked before other tabs reload.
      const response = await fetch(lock.action, {
        method: "POST",
        headers: { "X-CSRFToken": token },
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      });
      if (!response.ok) throw new Error();
      channel?.postMessage("lock");
      finish();
    } catch {
      lock.submit();
    }
  }
  lock.addEventListener("submit", (event) => {
    event.preventDefault();
    if (
      document.body.dataset.dirty &&
      !confirm("Niezapisane zmiany znikną. Zablokować dziennik?")
    )
      return;
    closeSession();
  });
  async function checkSession() {
    if (locked) return;
    if (Date.now() >= deadline) return closeSession();
    try {
      const result = await fetch("/sesja/", {
        method: "POST",
        headers: { "X-CSRFToken": token },
        cache: "no-store",
      });
      if (result.status !== 204) return closeSession();
      if (!locked && !document.hidden) {
        deadline = Date.now() + 900000;
        document.body.classList.remove("masked");
        warning.hidden = true;
      }
    } catch {
      if (document.body.classList.contains("masked")) closeSession();
      else warning.hidden = false;
    }
  }
  document.querySelector("#extend").addEventListener("click", checkSession);
  window.addEventListener("pagehide", mask);
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) checkSession();
  });
  document.addEventListener("visibilitychange", () =>
    document.hidden ? mask() : checkSession(),
  );
  setInterval(() => {
    if (Date.now() >= deadline) closeSession();
    else if (Date.now() >= deadline - 60000) warning.hidden = false;
  }, 1000);
  const notices = {
    "#zapisano": "Zapisano wpis",
    "#usunieto": "Usunięto wpis",
  };
  if (Object.hasOwn(notices, location.hash)) {
    const message = document.createElement("p");
    message.className = "notice";
    message.setAttribute("role", "status");
    message.textContent = notices[location.hash];
    document.body.append(message);
    history.replaceState(null, "", location.pathname);
    setTimeout(() => message.remove(), 3000);
  }
})();
