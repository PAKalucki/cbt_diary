// Keep private filters out of both URLs and the browser's POST history.
const results = document.querySelector("#results");
results.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const body = new URLSearchParams(new FormData(form));
  if (event.submitter?.name === "page") body.set("page", event.submitter.value);
  const error = document.querySelector("#filter-error");
  error.hidden = true;
  form.inert = true;
  try {
    const response = await fetch(form.action, {
      method: "POST",
      body,
      mode: "same-origin",
      signal: AbortSignal.timeout(15000),
    });
    if (response.redirected || response.status === 403) {
      location.replace("/odblokuj/");
      return;
    }
    if (!response.ok) throw new Error();
    const page = new DOMParser().parseFromString(
      await response.text(),
      "text/html",
    );
    const updated = page.querySelector("#results");
    if (!updated) throw new Error();
    results.replaceChildren(...updated.childNodes);
  } catch {
    error.hidden = false;
  } finally {
    form.inert = false;
  }
});
