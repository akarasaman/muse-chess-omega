const game = new Chess();
const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const historyEl = document.getElementById("history");
let selected = null;
const glyph = {
  w: {k:"♔",q:"♕",r:"♖",b:"♗",n:"♘",p:"♙"},
  b: {k:"♚",q:"♛",r:"♜",b:"♝",n:"♞",p:"♟"}
};
function render() {
  boardEl.innerHTML = "";
  const files = "abcdefgh";
  for (let rank=8; rank>=1; rank--) {
    for (let f=0; f<8; f++) {
      const square = files[f] + rank;
      const el = document.createElement("button");
      el.className = "square " + ((rank + f) % 2 === 0 ? "light" : "dark") + (selected===square ? " selected" : "");
      el.dataset.square = square;
      const piece = game.get(square);
      if (piece) {
        const span = document.createElement("span");
        span.className = "piece";
        span.textContent = glyph[piece.color][piece.type];
        el.appendChild(span);
      }
      el.addEventListener("click", () => clickSquare(square));
      boardEl.appendChild(el);
    }
  }
  const turn = game.turn() === "w" ? "White" : "Black";
  statusEl.textContent = game.isCheckmate() ? "Checkmate" : game.isDraw() ? "Draw" : turn + " to move" + (game.in_check() ? " · Check" : "");
  historyEl.innerHTML = "";
  game.history().forEach(move => {
    const li = document.createElement("li"); li.textContent = move; historyEl.appendChild(li);
  });
}
function clickSquare(square) {
  if (!selected) {
    const p = game.get(square);
    if (p && p.color === game.turn()) selected = square;
  } else {
    const result = game.move({from:selected, to:square, promotion:"q"});
    if (!result) {
      const p = game.get(square);
      selected = p && p.color === game.turn() ? square : null;
    } else selected = null;
  }
  render();
}
document.getElementById("reset").addEventListener("click", () => {game.reset();selected=null;render();});
document.getElementById("undo").addEventListener("click", () => {game.undo();selected=null;render();});
render();
