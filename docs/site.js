(() => {
  const input = document.getElementById("doc-search");
  const box = document.getElementById("search-results");
  const base = document.body.dataset.base || "";
  if (!input || !box) return;
  let index;
  const close = () => {
    box.hidden = true;
    input.setAttribute("aria-expanded", "false");
  };
  async function search() {
    const term = input.value.trim().toLowerCase();
    if (!term) {
      close();
      return;
    }
    try {
      index ||= await fetch(base + "search-index.json").then((response) => {
        if (!response.ok) throw new Error("Search index unavailable");
        return response.json();
      });
      if (term !== input.value.trim().toLowerCase()) return;
      const words = term.split(/\s+/);
      const results = index
        .filter((page) =>
          words.every((word) =>
            (page.title + " " + page.description + " " + page.text)
              .toLowerCase()
              .includes(word),
          ),
        )
        .sort((a, b) => {
          const score = (page) =>
            words.reduce(
              (total, word) =>
                total +
                (page.title.toLowerCase().includes(word) ? 4 : 0) +
                (page.description.toLowerCase().includes(word) ? 2 : 0),
              0,
            );
          return score(b) - score(a);
        })
        .slice(0, 8);
      box.replaceChildren();
      if (!results.length) {
        const message = document.createElement("div");
        message.className = "search-empty";
        message.textContent = "No matching pages.";
        box.append(message);
      }
      for (const page of results) {
        const link = document.createElement("a");
        link.href = base + page.url;
        const title = document.createElement("strong");
        title.textContent = page.title;
        const description = document.createElement("small");
        description.textContent = page.description;
        link.append(title, description);
        box.append(link);
      }
      box.hidden = false;
      input.setAttribute("aria-expanded", "true");
    } catch (_) {
      box.textContent = "Search is unavailable. Browse the navigation instead.";
      box.className = "search-results search-empty";
      box.hidden = false;
      input.setAttribute("aria-expanded", "true");
    }
  }
  input.addEventListener("input", search);
  input.addEventListener("focus", () => {
    if (input.value.trim()) search();
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".search-wrap")) close();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      close();
      input.blur();
    }
    if (
      event.key === "/" &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.altKey &&
      !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) &&
      !document.activeElement.isContentEditable
    ) {
      event.preventDefault();
      input.focus();
    }
  });
})();
