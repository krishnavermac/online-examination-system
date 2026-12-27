const reveal = document.querySelector("#reveal");
reveal?.addEventListener("click", () => {
  const input = reveal.previousElementSibling;
  const show = input.type === "password";
  input.type = show ? "text" : "password";
  reveal.setAttribute("aria-label", show ? "Hide password" : "Show password");
  reveal
    .querySelector("use")
    .setAttribute("href", "/static/img/icons.svg#" + (show ? "eyeOff" : "eye"));
});

document.querySelector("#search")?.addEventListener("input", (e) => {
  const query = e.target.value.trim().toLowerCase();
  const cards = [...document.querySelectorAll("[data-title]")];
  cards.forEach(
    (card) => (card.hidden = !card.dataset.title.toLowerCase().includes(query)),
  );
  document.querySelector("#none").hidden =
    !cards.length || cards.some((card) => !card.hidden);
});

document
  .querySelectorAll("[data-close]")
  .forEach((btn) => (btn.onclick = () => btn.closest("dialog").close()));
const intro = document.querySelector("#intro");
document.querySelectorAll("[data-start]:not([data-resume])").forEach((form) => {
  form.onsubmit = (event) => {
    event.preventDefault();
    document.querySelector("#exam-name").textContent = form.dataset.start;
    document.querySelector("#minutes").textContent = form.dataset.minutes;
    document.querySelector("#begin").onclick = () => form.submit();
    intro.showModal();
  };
});
