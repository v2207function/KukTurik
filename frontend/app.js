const inputEl = document.getElementById("input-text");
const bannerEl = document.getElementById("rune-banner");
const gridEl = document.getElementById("cards-grid");
const copyBtn = document.getElementById("copy-btn");

let timerId = null;

async function convertViaApi(text) {
  const res = await fetch("/api/convert", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text })
  });
  return res.json();
}

function render({ words, runeWords, rtlLine }) {
  bannerEl.textContent = rtlLine;
  gridEl.innerHTML = "";

  words.forEach((orig, i) => {
    const card = document.createElement("div");
    card.className = "card";

    const rDiv = document.createElement("div");
    rDiv.className = "r";
    rDiv.dir = "rtl";
    rDiv.textContent = runeWords[i];

    const tDiv = document.createElement("div");
    tDiv.className = "t";
    tDiv.textContent = orig;

    card.append(rDiv, tDiv);
    gridEl.append(card);
  });
}

async function update() {
  const data = await convertViaApi(inputEl.value);
  render(data);
}

copyBtn.addEventListener("click", () => {
  navigator.clipboard.writeText(bannerEl.textContent).then(() => {
    copyBtn.textContent = "Көшірілді!";
    setTimeout(() => (copyBtn.textContent = "Көшіру"), 1200);
  });
});

inputEl.addEventListener("input", () => {
  clearTimeout(timerId);
  timerId = setTimeout(update, 120);
});

update();