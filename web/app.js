(() => {
  "use strict";

  if (typeof Chess === "undefined") {
    document.getElementById("status").textContent =
      "chess.jsを読み込めません。通信状態を確認して再読み込みしてください。";
    return;
  }

  const game = new Chess();
  const boardEl = document.getElementById("board");
  const statusEl = document.getElementById("status");
  const historyEl = document.getElementById("history");
  const resetEl = document.getElementById("reset");
  const undoEl = document.getElementById("undo");

  let selectedSquare = null;
  let legalTargets = [];

  const glyph = {
    w: { k: "♔", q: "♕", r: "♖", b: "♗", n: "♘", p: "♙" },
    b: { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" }
  };

  function getStatusText() {
    const side = game.turn() === "w" ? "白" : "黒";

    if (game.in_checkmate()) {
      return `チェックメイト — ${side === "白" ? "黒" : "白"}の勝ち`;
    }
    if (game.in_draw()) return "引き分け";
    if (game.in_check()) return `${side}の番です — チェック`;
    return `${side}の番です`;
  }

  function renderHistory() {
    historyEl.innerHTML = "";
    const moves = game.history();

    for (let i = 0; i < moves.length; i += 2) {
      const li = document.createElement("li");
      li.textContent = `${Math.floor(i / 2) + 1}. ${moves[i]}${moves[i + 1] ? "  " + moves[i + 1] : ""}`;
      historyEl.appendChild(li);
    }
  }

  function renderBoard() {
    boardEl.innerHTML = "";
    const files = "abcdefgh";

    for (let rank = 8; rank >= 1; rank--) {
      for (let fileIndex = 0; fileIndex < 8; fileIndex++) {
        const square = files[fileIndex] + rank;
        const piece = game.get(square);
        const isLight = (rank + fileIndex) % 2 === 1;

        const button = document.createElement("button");
        button.type = "button";
        button.className = `square ${isLight ? "light" : "dark"}`;
        button.dataset.square = square;
        button.setAttribute("aria-label", square);

        if (selectedSquare === square) button.classList.add("selected");
        if (legalTargets.includes(square)) button.classList.add("legal-target");

        if (piece) {
          const span = document.createElement("span");
          span.className = `piece ${piece.color === "w" ? "white-piece" : "black-piece"}`;
          span.textContent = glyph[piece.color][piece.type];
          span.setAttribute("aria-hidden", "true");
          button.appendChild(span);
        }

        button.addEventListener("click", () => onSquareClick(square));
        boardEl.appendChild(button);
      }
    }
  }

  function render() {
    renderBoard();
    statusEl.textContent = getStatusText();
    renderHistory();
    undoEl.disabled = game.history().length === 0;
  }

  function clearSelection() {
    selectedSquare = null;
    legalTargets = [];
  }

  function onSquareClick(square) {
    if (game.game_over()) return;

    const piece = game.get(square);

    if (selectedSquare === null) {
      if (piece && piece.color === game.turn()) {
        selectedSquare = square;
        legalTargets = game.moves({ square, verbose: true }).map(move => move.to);
      }
      render();
      return;
    }

    if (square === selectedSquare) {
      clearSelection();
      render();
      return;
    }

    // chess.js 0.10.3 API. Illegal moves return null.
    const move = game.move({
      from: selectedSquare,
      to: square,
      promotion: "q"
    });

    if (move) {
      clearSelection();
    } else if (piece && piece.color === game.turn()) {
      // Allow selecting another piece of the side to move.
      selectedSquare = square;
      legalTargets = game.moves({ square, verbose: true }).map(item => item.to);
    } else {
      clearSelection();
    }

    render();
  }

  resetEl.addEventListener("click", () => {
    game.reset();
    clearSelection();
    render();
  });

  undoEl.addEventListener("click", () => {
    game.undo();
    clearSelection();
    render();
  });

  render();
})();
