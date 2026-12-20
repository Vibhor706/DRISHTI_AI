// Keep native selection, keyboard and accessible names on platforms whose
// native select painter clips the text in a high-contrast theme.
function decorate() {
  for (const el of document.querySelectorAll("select:not(.native)")) {
    const span = document.createElement("span"),
      caption = document.createElement("span");
    span.className = "choice";
    el.classList.add("native");
    caption.setAttribute("aria-hidden", "true");
    el.before(span);
    span.append(caption, el);
    function sync() {
      caption.textContent = el.selectedOptions[0]?.textContent || "Choose";
    }
    sync();
    el.addEventListener("change", sync);
  }
}
decorate();
new MutationObserver(decorate).observe(document.body, {
  childList: true,
  subtree: true,
});
