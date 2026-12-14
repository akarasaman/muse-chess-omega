(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const statusEl = $("status");
  const boardEl = $("board");
  const historyEl = $("history");
  const engineStateEl = $("engineState");
  const engineDepthEl = $("engineDepth");
  const engineEvalEl = $("engineEval");
  const resetEl = $("reset");
  const undoEl = $("undo");

  if (typeof Chess === "undefined") {
    statusEl.textContent = "chess.jsを読み込めません。通信状態を確認してください。";
    engineStateEl.textContent = "利用不可";
    return;
  }

  const game = new Chess();
  let selectedSquare = null;
  let legalTargets = [];
  let engine = null;
  let engineReady = false;
  let engineBusy = false;
  let activeSearchFen = null;
  let searchEpoch = 0;
  let activeSearchEpoch = -1;

  // jsDelivr refuses the stockfish package (size limit), so load the same
  // pinned build from unpkg. A Worker must be same-origin, so start it from
  // a Blob that importScripts the engine; stockfish.js finds its .wasm from
  // the URL in the worker URL's #hash.
  const STOCKFISH_BASE =
    "https://unpkg.com/stockfish@19.0.1/bin/stockfish-19-lite-single";

  const glyph = {
    w: { k: "♔", q: "♕", r: "♖", b: "♗", n: "♘", p: "♙" },
    b: { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" }
  };

  function setStatus(message) {
    statusEl.textContent = message;
  }

  function clearSelection() {
    selectedSquare = null;
    legalTargets = [];
  }

  function gameStatus() {
    if (game.in_checkmate()) return "チェックメイト — " + (game.turn() === "w" ? "Stockfish" : "あなた") + "の勝ち";
    if (game.in_draw()) return "引き分け";
    if (game.in_check()) return (game.turn() === "w" ? "あなた" : "Stockfish") + "はチェックされています";
    return game.turn() === "w" ? "あなたの番です（白）" : "Stockfishの番です（黒）";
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
    renderHistory();
    undoEl.disabled = game.history().length === 0 || engineBusy;
    if (game.game_over()) {
      setStatus(gameStatus());
    } else if (engineBusy) {
      setStatus("Stockfishが思考中…");
    } else if (game.turn() === "w") {
      setStatus(gameStatus());
    }
  }

  function initEngine() {
    try {
      const boot = URL.createObjectURL(new Blob(
        [`importScripts("${STOCKFISH_BASE}.js");`],
        { type: "application/javascript" }
      ));
      engine = new Worker(`${boot}#${encodeURIComponent(`${STOCKFISH_BASE}.wasm`)}`);
    } catch (error) {
      engineStateEl.textContent = "起動失敗";
      setStatus("エンジンを起動できません。Safariで再読み込みしてください。");
      return;
    }

    engine.onmessage = (event) => {
      const line = String(event.data || "");

      if (line === "uciok") {
        engine.postMessage("isready");
      } else if (line === "readyok") {
        engineReady = true;
        engineStateEl.textContent = "準備完了";
        engineDepthEl.textContent = "待機中";
        setStatus("準備完了。白番から開始できます。");
      } else if (line.startsWith("info ")) {
        const depth = line.match(/\bdepth (\d+)/);
        const score = line.match(/\bscore (cp|mate) (-?\d+)/);
        if (depth) engineDepthEl.textContent = depth[1];
        if (score) {
          const value = Number(score[2]);
          engineEvalEl.textContent = score[1] === "mate"
            ? `Mate ${value}`
            : `${(value / 100).toFixed(2)}（黒視点ではなくエンジン視点）`;
        }
      } else if (line.startsWith("bestmove ")) {
        const uciMove = line.split(/\s+/)[1];
        finishEngineMove(uciMove);
      }
    };

    engine.onerror = () => {
      engineBusy = false;
      engineReady = false;
      engineStateEl.textContent = "読み込みエラー";
      setStatus("Stockfishの読み込みに失敗しました。ページを再読み込みしてください。");
      render();
    };

    engineStateEl.textContent = "ダウンロード中";
    engine.postMessage("uci");
  }

  function askEngine() {
    if (!engineReady || engineBusy || game.game_over() || game.turn() !== "b") return;
    engineBusy = true;
    activeSearchFen = game.fen();
    activeSearchEpoch = searchEpoch;
    engineStateEl.textContent = "思考中";
    engineDepthEl.textContent = "探索中";
    render();
    engine.postMessage("position fen " + activeSearchFen);
    // Fixed, mobile-friendly search depth for the first integration.
    engine.postMessage("go depth 12");
  }

  function finishEngineMove(uciMove) {
    if (!engineBusy) return;
    engineBusy = false;

    // Ignore results belonging to a position that has since changed.
    if (activeSearchEpoch !== searchEpoch || activeSearchFen !== game.fen()) {
      activeSearchFen = null;
      render();
      return;
    }
    activeSearchFen = null;

    if (!uciMove || uciMove === "(none)") {
      engineStateEl.textContent = "待機中";
      render();
      return;
    }

    // Ignore a stale result if the user reset or undid during search.
    const result = game.move({
      from: uciMove.slice(0, 2),
      to: uciMove.slice(2, 4),
      promotion: uciMove.length > 4 ? uciMove[4] : "q"
    });

    if (!result) {
      engineStateEl.textContent = "手の適用に失敗";
      setStatus("AIの着手を反映できませんでした。ページを再読み込みしてください。");
      render();
      return;
    }

    engineStateEl.textContent = "準備完了";
    engineDepthEl.textContent = "完了";
    clearSelection();
    render();
  }

  function onSquareClick(square) {
    if (!engineReady || engineBusy || game.game_over() || game.turn() !== "w") return;

    const piece = game.get(square);

    if (selectedSquare === null) {
      if (piece && piece.color === "w") {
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

    const move = game.move({
      from: selectedSquare,
      to: square,
      promotion: "q"
    });

    if (move) {
      clearSelection();
      render();
      if (!game.game_over()) askEngine();
      return;
    }

    if (piece && piece.color === "w") {
      selectedSquare = square;
      legalTargets = game.moves({ square, verbose: true }).map(item => item.to);
    } else {
      clearSelection();
    }
    render();
  }

  resetEl.addEventListener("click", () => {
    if (engine && engineBusy) engine.postMessage("stop");
    searchEpoch += 1;
    engineBusy = false;
    activeSearchFen = null;
    game.reset();
    clearSelection();
    engineDepthEl.textContent = "待機中";
    engineEvalEl.textContent = "—";
    render();
    if (engineReady) {
      engineStateEl.textContent = "準備完了";
      setStatus("白番から開始できます。");
    }
  });

  undoEl.addEventListener("click", () => {
    if (engineBusy) return;
    // Undo the engine reply and the user's preceding move, if present.
    if (game.turn() === "w" && game.history().length >= 2) {
      game.undo();
      game.undo();
    } else if (game.history().length > 0) {
      game.undo();
    }
    clearSelection();
    render();
  });

  render();
  initEngine();
})();
