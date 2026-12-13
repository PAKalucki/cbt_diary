(() => {
  const form = document.querySelector("#editor");
  if (!form) return;
  const get = (id) => document.getElementById(id);
  const data = (id) => JSON.parse(get(id).textContent);
  const groups = data("groups");
  const families = Object.keys(groups);
  const save = form.querySelector(".save");
  const labels = { unknown: "Trudno powiedzieć", other: "Inna emocja" };
  for (const [family, words] of Object.entries(groups)) {
    words.forEach((word, index) => {
      labels[family + "-" + index] = word;
    });
  }
  const familyOf = (code) => code.split("-")[0];
  const normalize = (text) =>
    text
      .toLowerCase()
      .replaceAll("ł", "l")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  const press = (node, state) => node.setAttribute("aria-pressed", state);
  const element = (tag, text = "") => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  function button(text, action) {
    const node = element("button", text);
    node.type = "button";
    node.addEventListener("click", action);
    return node;
  }
  function reveal(node) {
    if (
      matchMedia("(pointer:coarse)").matches &&
      node.getBoundingClientRect().bottom > innerHeight
    ) {
      node.scrollIntoView({
        block: "end",
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "instant"
          : "smooth",
      });
    }
  }
  let busy = false;
  function dirty() {
    document.body.dataset.dirty = "true";
  }
  function clean() {
    delete document.body.dataset.dirty;
  }
  form.addEventListener("input", dirty);
  document.addEventListener("closing", clean);
  window.addEventListener("beforeunload", (event) => {
    if (document.body.dataset.dirty) {
      event.preventDefault();
      event.returnValue = true;
    }
  });

  function setupList(target, select) {
    const search = element("input");
    search.type = "search";
    search.spellcheck = false;
    search.placeholder = "Szukaj emocji";
    search.setAttribute("aria-label", "Szukaj emocji");
    const list = element("div");
    list.className = "family-list";
    function filter() {
      const query = normalize(search.value.trim());
      const matches = Object.entries(labels).filter(
        ([code, label]) =>
          groups[familyOf(code)] &&
          (query ? normalize(label).includes(query) : code.endsWith("-0")),
      );
      list.replaceChildren(
        ...matches.map(([code, label]) => {
          const item = button(label, () => select(code));
          const dot = element("span");
          dot.className = "dot " + familyOf(code);
          item.prepend(dot);
          item.dataset.code = code;
          return item;
        }),
      );
      if (!matches.length) list.append(element("p", "Brak wyników"));
    }
    search.addEventListener("input", (event) => {
      event.stopPropagation();
      filter();
    });
    search.addEventListener("keydown", (event) => {
      if (event.key === "Enter") event.preventDefault();
    });
    target.append(search, list);
    filter();
  }

  function picker(root, initial, after) {
    const find = (selector) => root.querySelector(selector);
    const chosen = find(".chosen"),
      ratings = find(".ratings"),
      custom = find(".custom input");
    const other = after ? find(".other") : get("custom");
    const unsure = after ? find(".unsure") : get("unknown");
    const list = after ? find(".options") : get("list");
    const selected = [...initial];
    const choices = find(".choices");
    const more = find(".more");
    const visibleCount = 6;
    function expand(expanded) {
      more.setAttribute("aria-expanded", expanded);
      let hidden = 0;
      Array.from(choices.children).forEach((option, index) => {
        option.hidden =
          !expanded && index >= visibleCount && option.dataset.code !== code;
        if (option.hidden) hidden++;
      });
      more.hidden = !expanded && !hidden;
      more.textContent = expanded
        ? "Pokaż mniej"
        : "Więcej słów (+" + hidden + ")";
    }
    more.onclick = () => {
      const opening = more.getAttribute("aria-expanded") !== "true";
      expand(opening);
      if (opening)
        choices.children[visibleCount].focus({ preventScroll: true });
      else more.focus();
      reveal(more);
    };
    let code = "",
      score = null;
    const label = () => (code === "other" ? custom.value.trim() : labels[code]);
    const valid = () => Boolean(label() && score !== null);
    const current = () => ({ code, score, label: label() });
    const values = () => (valid() ? [...selected, current()] : selected);
    const toggle = () => {
      const active = familyOf(code);
      for (const node of list.querySelectorAll("button"))
        press(node, node.dataset.code === code);
      for (const node of find(".choices").children)
        press(node, node.dataset.code === code);
      press(other, code === "other");
      press(unsure, code === "unknown");
      if (!after) {
        for (const node of document.querySelectorAll(".sector")) {
          const checked = node.dataset.family === active;
          press(node, checked);
          node.querySelector(".tick").textContent = checked ? "✓" : "";
        }
      }
    };
    function update() {
      find(".emotion").textContent =
        labels[code] ||
        (selected.length ? "Co jeszcze czujesz?" : "Wybierz emocję");
      find(".hint").textContent = groups[familyOf(code)]
        ? "Jeśli chcesz, wybierz dokładniejsze słowo."
        : code
          ? ""
          : "Zacznij od słowa, które najlepiej pasuje.";
      find(".custom").hidden = code !== "other";
      find(".clear").hidden = !code;
      find(".score").textContent = (score ?? "–") + " / 10";
      find(".add").disabled = !valid();
      find(".selection").hidden = after && !code;
      for (const node of ratings.children) {
        node.disabled = !code;
        press(node, score === Number(node.textContent));
      }
      toggle();
      sync();
    }
    function select(newCode, word = "") {
      dirty();
      code = newCode;
      if (code === "other") custom.value = word;
      const family = familyOf(code);
      choices.replaceChildren();
      choices.hidden = !groups[family];
      if (groups[family]) {
        groups[family].slice(1).forEach((text, i) => {
          const sub = family + "-" + (i + 1);
          const option = button(text, () => {
            code = code === sub ? family + "-0" : sub;
            dirty();
            if (more.getAttribute("aria-expanded") === "false") expand(false);
            update();
            reveal(ratings);
          });
          option.dataset.code = sub;
          choices.append(option);
        });
      }
      expand(false);
      update();
      if (code === "other") custom.focus();
      else if (code) reveal(ratings);
    }
    function clear() {
      score = null;
      select("");
    }
    function redraw() {
      chosen.replaceChildren();
      selected.forEach((item, index) => {
        const edit = button(item.label + " " + item.score + "/10", () => {
          if (code && !valid())
            return showError("Dokończ wybór emocji lub go wyczyść.");
          selected.splice(index, 1);
          if (valid()) selected.push(current());
          redraw();
          score = item.score;
          select(item.code, item.label);
        });
        edit.title = "Zmień emocję";
        const remove = button("×", () => {
          selected.splice(index, 1);
          dirty();
          redraw();
          update();
        });
        remove.setAttribute("aria-label", "Usuń emocję " + item.label);
        const pair = element("span");
        pair.className = "pair";
        pair.append(edit, remove);
        chosen.append(pair);
      });
    }
    find(".add").onclick = () => {
      if (!valid()) return;
      selected.push(current());
      redraw();
      clear();
      const target = after ? list : document.querySelector(".left");
      target.scrollIntoView({ block: "nearest" });
      (target.querySelector("input:not([hidden])") &&
      !target.querySelector("#list[hidden]")
        ? target.querySelector("input")
        : target.querySelector(".sector")
      )?.focus({ preventScroll: true });
    };
    find(".clear").onclick = clear;
    custom.oninput = update;
    other.onclick = () => select("other");
    unsure.onclick = () => select("unknown");
    setupList(list, select);
    if (after) find(".low").textContent = "Minęła";
    for (let i = after ? 0 : 1; i <= 10; i++)
      ratings.append(
        button(i, () => {
          score = i;
          dirty();
          update();
          if (!save.disabled) reveal(save);
        }),
      );
    redraw();
    return {
      update,
      select,
      values,
      incomplete: () => Boolean(code && !valid()),
    };
  }

  const before = picker(get("primary-picker"), data("before"), false);
  const after = picker(get("reassessment"), data("after"), true);
  function sync() {
    const feelings = before.values();
    save.disabled =
      busy || !feelings.length || before.incomplete() || after.incomplete();
    get("recap").textContent =
      feelings.map((f) => f.label + " " + f.score + "/10").join(", ") ||
      "Wybierz emocje powyżej.";
    const repeat = document.querySelector(".repeat");
    repeat.replaceChildren(
      ...feelings.map((item) =>
        button(item.label, () => after.select(item.code, item.label)),
      ),
    );
  }

  const wheel = get("wheel");
  const svg = (tag, attrs) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(attrs))
      node.setAttribute(name, value);
    return node;
  };
  const point = (angle, r) => [
    220 + r * Math.sin(angle),
    220 - r * Math.cos(angle),
  ];
  families.forEach((family, i) => {
    const angle = (i * 2 * Math.PI) / families.length,
      half = Math.PI / families.length;
    const start = angle - half,
      end = angle + half;
    const name = groups[family][0];
    const group = svg("g", {
      class: "sector " + family,
      tabindex: 0,
      role: "button",
      "aria-label": name,
      "data-family": family,
    });
    const path = svg("path", {
      d: [
        "M",
        point(start, 216),
        "A216 216 0 0 1",
        point(end, 216),
        "L",
        point(end, 72),
        "A72 72 0 0 0",
        point(start, 72),
        "Z",
      ].join(" "),
    });
    const [x, y] = point(angle, 149);
    const label = svg("text", { x, y });
    label.textContent = name;
    const [tx, ty] = point(angle, 101);
    group.append(path, label, svg("text", { x: tx, y: ty, class: "tick" }));
    const select = () => before.select(family + "-0");
    group.addEventListener("click", select);
    group.addEventListener("keydown", (event) => {
      if (event.key === " " || event.key === "Enter") {
        event.preventDefault();
        select();
      }
    });
    wheel.append(group);
  });
  function mode(list) {
    wheel.toggleAttribute("hidden", list);
    get("list").hidden = !list;
    press(get("show-list"), list);
    press(get("show-wheel"), !list);
    if (list) get("list").querySelector("input").focus();
  }
  get("show-wheel").onclick = () => mode(false);
  get("show-list").onclick = () => mode(true);
  before.update();
  after.update();

  const dateMenu = document.querySelector(".date-picker");
  const { day, clock } = form.elements;
  function updateTime() {
    form.querySelectorAll("[name=fold]").forEach((radio) => {
      radio.checked = false;
    });
    form.querySelector(".fold").hidden = true;
    if (day.value && clock.value) {
      const date = new Date(day.value + "T12:00:00Z");
      const display = date.toLocaleDateString("pl-PL", {
        timeZone: "UTC",
        weekday: "long",
        year: "numeric",
        month: "long",
        day: "numeric",
      });
      get("datetime").textContent = display + " · " + clock.value;
    }
  }
  day.oninput = clock.oninput = updateTime;
  get("date-ok").onclick = () => {
    dateMenu.open = false;
  };
  document.addEventListener("click", (event) => {
    if (!dateMenu.contains(event.target)) dateMenu.open = false;
  });
  function showError(text) {
    const error = get("form-error");
    error.textContent = text;
    error.hidden = false;
    error.scrollIntoView({ block: "nearest" });
    if (text.includes("godzin") || text.includes("czas")) {
      dateMenu.open = true;
      if (text.includes("dwa razy"))
        document.querySelector(".fold").hidden = false;
      dateMenu.scrollIntoView({ block: "start" });
    }
  }
  async function send(url, fields, redirect) {
    if (busy) return;
    busy = true;
    form.inert = true;
    sync();
    get("form-error").hidden = true;
    try {
      const result = await fetch(url, {
        method: "POST",
        body: fields,
        signal: AbortSignal.timeout(15000),
      });
      if (result.status === 401 || result.status === 403) {
        clean();
        location.replace("/odblokuj/");
        return;
      }
      if (!result.ok) {
        const problem = await result.json();
        showError(problem.error);
        return;
      }
      clean();
      history.replaceState(null, "", redirect);
      location.reload();
    } catch {
      showError(
        "Nie udało się potwierdzić zapisu. Sprawdź połączenie i spróbuj ponownie.",
      );
    } finally {
      busy = false;
      form.inert = false;
      sync();
    }
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (save.disabled) return;
    const params = new URLSearchParams(new FormData(form));
    params.set("feelings", JSON.stringify(before.values()));
    params.set("after", JSON.stringify(after.values()));
    send(
      form.action,
      params,
      (form.elements.revision.value === "0" ? "/" : "/historia/") + "#zapisano",
    );
  });
  get("delete")?.addEventListener("click", (event) => {
    if (!confirm("Usunąć ten wpis? Tej operacji nie można cofnąć.")) return;
    send(
      event.currentTarget.dataset.url,
      new URLSearchParams({
        csrfmiddlewaretoken: form.elements.csrfmiddlewaretoken.value,
        revision: form.elements.revision.value,
        confirm: "yes",
      }),
      "/historia/#usunieto",
    );
  });
})();
