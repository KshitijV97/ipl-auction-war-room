// Scoreboard data. Purses in ₹ crore.
// 2026 after: iplt20.com published final purses (matched by the replay).
// 2027 before: published pre-auction purses and open slots (secondary source).
const BOARDS = {
  "2027": {
    caption: "Purse left and open slots before the 2027 Mini Auction on 16 December 2026. Every team gets ₹130 Cr for the season.",
    teams: [
      ["LSG", 47.45, "7 slots, 3 overseas"],
      ["KKR", 41.65, "8 slots, 3 overseas"],
      ["SRH", 40.15, "7 slots, 3 overseas"],
      ["DC", 39.5, "9 slots, 4 overseas"],
      ["MI", 32.6, "9 slots, 2 overseas"],
      ["CSK", 28.05, "6 slots, 2 overseas"],
      ["RR", 27.05, "6 slots, 3 overseas"],
      ["PBKS", 18.6, "6 slots, 2 overseas"],
      ["RCB", 14.15, "5 slots, 1 overseas"],
      ["GT", 8.75, "3 slots, 2 overseas"],
    ],
  },
  "2026": {
    caption: "Purse left after the 2026 Mini Auction. Every squad finished full at 25 players. Our replay reproduces each figure exactly.",
    teams: [
      ["SRH", 5.45, "25 players, 8 overseas"],
      ["LSG", 4.55, "25 players, 7 overseas"],
      ["PBKS", 3.5, "25 players, 8 overseas"],
      ["RR", 2.65, "25 players, 8 overseas"],
      ["CSK", 2.4, "25 players, 8 overseas"],
      ["GT", 1.95, "25 players, 7 overseas"],
      ["MI", 0.55, "25 players, 8 overseas"],
      ["KKR", 0.45, "25 players, 8 overseas"],
      ["DC", 0.35, "25 players, 8 overseas"],
      ["RCB", 0.25, "25 players, 8 overseas"],
    ],
  },
};

const list = document.querySelector("[data-slots]");
const caption = document.querySelector("[data-caption]");
const buttons = document.querySelectorAll("[data-board]");

function render(key, animate) {
  const board = BOARDS[key];
  caption.textContent = board.caption;
  list.innerHTML = "";
  board.teams.forEach(([team, purse, detail], i) => {
    const li = document.createElement("li");
    li.className = "slot" + (animate ? " flip" : "");
    if (animate) li.style.animationDelay = `${i * 40}ms`;
    li.innerHTML =
      `<span class="team">${team}</span>` +
      `<span class="purse">₹${purse.toFixed(2)} Cr</span>` +
      `<span class="detail">${detail}</span>`;
    list.appendChild(li);
  });
  buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.board === key)));
}

// ?board=2026 opens the after-auction scoreboard; picking a board keeps the link shareable.
function pick(key) {
  render(key, true);
  history.replaceState(null, "", (key === "2027" ? location.pathname : `?board=${key}`) + location.hash);
}

buttons.forEach((b) => b.addEventListener("click", () => pick(b.dataset.board)));
const asked = new URLSearchParams(location.search).get("board");
render(BOARDS[asked] ? asked : "2027", true);
