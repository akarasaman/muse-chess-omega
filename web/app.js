(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const statusEl = $("status");
  const boardEl = $("board");
  const historyEl = $("history");
  const engineStateEl = $("engineState");
  const engineDepthEl = $("engineDepth");
  const engineDepthSelect = $("engineDepthSelect");
  const engineEvalEl = $("engineEval");
  const resetEl = $("reset");
  const undoEl = $("undo");
  const fenInputEl = $("fenInput");
  const loadFenEl = $("loadFen");
  const analyzeFenEl = $("analyzeFen");
  const adaptiveFenEl = $("adaptiveFen");
  const adaptiveModeSelect = $("adaptiveModeSelect");
  const analysisResultEl = $("analysisResult");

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
  // v0.3d Position Lab: analysis searches never apply a move to the game.
  let analysisMode = false;
  let pendingSearch = null;
  // v0.5 Adaptive Search experiment: per-depth history of the current
  // search, plus controller state for the two-stage Position Lab analysis.
  let searchHistory = [];
  let adaptiveStage = 0;
  let adaptiveFirst = null;
  let adaptiveMode = "move";
  let adaptiveProbe = null;
  let probeScores = {};
  // v0.3b benchmark metrics from the latest UCI info line.
  let searchMetrics = {
    depth: 0,
    nodes: 0,
    nps: 0,
    time: 0,
    score: null,
    side: null,
    lastInfoLine: null
  };

  function resetSearchMetrics(side) {
    searchMetrics = { depth: 0, nodes: 0, nps: 0, time: 0, score: null, side, lastInfoLine: null };
    searchHistory = [];
  }

  function historySummary(history) {
    return history
      .filter((entry) => entry.depth >= 6)
      .map((entry) => {
        const score = typeof entry.score === "number"
          ? (entry.score / 100).toFixed(2)
          : String(entry.score);
        return `D${entry.depth}: ${score} ${entry.pv.split(/\s+/).slice(0, 4).join(" ")}`;
      })
      .join("\n");
  }

  // Instability of the last depths of a D12 search: bestmove changes and
  // evaluation swing. Recorded separately so thresholds can be tuned.
  function instability(history) {
    const tail = history.filter((entry) => entry.depth >= 9);
    const moves = tail.map((entry) => entry.pv.split(/\s+/)[0]);
    const scores = tail
      .map((entry) => entry.score)
      .filter((score) => typeof score === "number");
    const moveChanges = moves.filter((move, i) => i > 0 && move !== moves[i - 1]).length;
    const evalSwing = scores.length
      ? Math.max(...scores) - Math.min(...scores)
      : 0;
    return { moveChanges, evalSwing, unstable: moveChanges > 0 || evalSwing >= 30 };
  }

  // Start a search only after ucinewgame + isready/readyok, so every
  // measurement begins from the same cleared search state.
  function startSearch(fen, depth, analysis, multipv) {
    analysisMode = analysis;
    engineBusy = true;
    activeSearchFen = fen;
    activeSearchEpoch = searchEpoch;
    resetSearchMetrics(fen.split(/\s+/)[1] || "w");
    engineStateEl.textContent = analysis ? "分析中" : "思考中";
    engineDepthEl.textContent = "探索中";
    render();
    pendingSearch = { fen, depth, multipv: multipv || 1 };
    probeScores = {};
    engine.postMessage("ucinewgame");
    engine.postMessage("isready");
  }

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
    engineDepthSelect.disabled = engineBusy;
    loadFenEl.disabled = engineBusy;
    analyzeFenEl.disabled = engineBusy || !engineReady;
    adaptiveFenEl.disabled = engineBusy || !engineReady;
    adaptiveModeSelect.disabled = engineBusy;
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
        if (pendingSearch) {
          const { fen, depth, multipv } = pendingSearch;
          pendingSearch = null;
          engine.postMessage("setoption name MultiPV value " + multipv);
          engine.postMessage("position fen " + fen);
          engine.postMessage("go depth " + depth);
        } else {
          engineStateEl.textContent = "準備完了";
          engineDepthEl.textContent = "待機中";
          setStatus("準備完了。白番から開始できます。");
          render();
        }
      } else if (line.startsWith("info ")) {
        const depth = line.match(/\bdepth (\d+)/);
        const score = line.match(/\bscore (cp|mate) (-?\d+)/);
        const nodes = line.match(/\bnodes (\d+)/);
        const nps = line.match(/\bnps (\d+)/);
        const time = line.match(/\btime (\d+)/);
        // Only main search info lines carry nodes; currmove/string lines
        // must not overwrite the metrics or the recorded final info line.
        if (!nodes) return;
        const multipvMatch = line.match(/\bmultipv (\d+)/);
        const multipvIndex = multipvMatch ? Number(multipvMatch[1]) : 1;
        if (score && score[1] === "cp") probeScores[multipvIndex] = Number(score[2]);
        if (multipvIndex > 1) return;
        searchMetrics.lastInfoLine = line;
        const pvMatch = line.match(/\bpv (.+)$/);
        const seldepthMatch = line.match(/\bseldepth (\d+)/);
        if (depth && pvMatch) {
          const entry = {
            depth: Number(depth[1]),
            seldepth: seldepthMatch ? Number(seldepthMatch[1]) : null,
            score: score
              ? (score[1] === "mate" ? `mate ${score[2]}` : Number(score[2]))
              : null,
            nodes: Number(nodes[1]),
            time: time ? Number(time[1]) : null,
            pv: pvMatch[1]
          };
          const existing = searchHistory.findIndex((item) => item.depth === entry.depth);
          if (existing >= 0) searchHistory[existing] = entry;
          else searchHistory.push(entry);
        }
        if (depth) searchMetrics.depth = Number(depth[1]);
        searchMetrics.nodes = Number(nodes[1]);
        if (nps) searchMetrics.nps = Number(nps[1]);
        if (time) searchMetrics.time = Number(time[1]);
        if (score) {
          const value = Number(score[2]);
          searchMetrics.score = score[1] === "mate" ? `mate ${value}` : value;
          engineEvalEl.textContent =
            score[1] === "mate"
              ? `Mate ${value}`
              : `${(value / 100).toFixed(2)}（エンジン視点）`;
        }
        {
          const formatNumber = (n) =>
            n >= 1000000
              ? (n / 1000000).toFixed(2) + "M"
              : n >= 1000
                ? (n / 1000).toFixed(1) + "k"
                : String(n);
          engineDepthEl.textContent =
            `D${searchMetrics.depth} | ` +
            `${formatNumber(searchMetrics.nodes)} nodes | ` +
            `${formatNumber(searchMetrics.nps)} NPS | ` +
            `${searchMetrics.time} ms`;
        }
      } else if (line.startsWith("bestmove ")) {
        const uciMove = line.split(/\s+/)[1];
        console.log("MUSE BENCHMARK:", {
          ...searchMetrics,
          bestmove: uciMove,
          history: searchHistory
        });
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
    startSearch(game.fen(), Number(engineDepthSelect.value), false);
  }

  function finishAdaptive(finalMove, extended) {
    const first = adaptiveFirst;
    const totalNodes = first.nodes + (adaptiveProbe ? adaptiveProbe.nodes : 0);
    const totalTime = first.time + (adaptiveProbe ? adaptiveProbe.time : 0);
    adaptiveStage = 0;
    analysisMode = false;
    activeSearchFen = null;
    engineStateEl.textContent = "準備完了";
    analysisResultEl.textContent =
      `適応型[${adaptiveMode === "move" ? "Move Agreement" : "Evaluation Stability"}]: D12で終了（延長なし）\n` +
      `Bestmove: ${finalMove}\n` +
      `D12評価: ${typeof first.score === "number" ? (first.score / 100).toFixed(2) : first.score}（エンジン視点）\n` +
      (adaptiveProbe ? `D8プローブ: 候補差 ${adaptiveProbe.margin}cp / ${adaptiveProbe.nodes.toLocaleString()} nodes\n` : "") +
      `合計Nodes: ${totalNodes.toLocaleString()} / 合計Time: ${totalTime} ms\n` +
      `History:\n${historySummary(first.history)}`;
    adaptiveFirst = null;
    adaptiveProbe = null;
    render();
  }

  function finishEngineMove(uciMove) {
    if (!engineBusy) return;
    engineBusy = false;

    if (analysisMode) {
      const stale = activeSearchEpoch !== searchEpoch;
      const fen = activeSearchFen;
      if (adaptiveStage === 1 && !stale) {
        const judge = instability(searchHistory);
        adaptiveFirst = {
          bestmove: uciMove, score: searchMetrics.score,
          nodes: searchMetrics.nodes, time: searchMetrics.time,
          history: searchHistory, judge, reasons: []
        };
        if (judge.unstable) adaptiveFirst.reasons.push("A:不安定");
        if (adaptiveMode === "eval") {
          if (searchMetrics.nodes <= 20000) adaptiveFirst.reasons.push("C:低コスト");
          if (adaptiveFirst.reasons.length) {
            adaptiveStage = 3;
            analysisResultEl.textContent =
              `適応型[Evaluation Stability]: 延長理由 ${adaptiveFirst.reasons.join(" / ")} → D16へ延長中…`;
            startSearch(fen, 16, true);
            return;
          }
          return finishAdaptive(uciMove, false);
        }
        adaptiveStage = 2;
        analysisResultEl.textContent = "適応型[Move Agreement]: D8 MultiPVプローブ中…";
        startSearch(fen, 8, true, 2);
        return;
      }
      if (adaptiveStage === 2 && !stale) {
        const margin = (1 in probeScores && 2 in probeScores)
          ? Math.abs(probeScores[1] - probeScores[2]) : null;
        adaptiveProbe = { margin, nodes: searchMetrics.nodes, time: searchMetrics.time,
                          score1: probeScores[1] ?? null, score2: probeScores[2] ?? null };
        if (margin !== null && margin <= 5) adaptiveFirst.reasons.push("候補差" + margin + "cp");
        if (adaptiveFirst.reasons.length) {
          adaptiveStage = 3;
          analysisResultEl.textContent =
            `適応型[Move Agreement]: 延長理由 ${adaptiveFirst.reasons.join(" / ")} → D16へ延長中…`;
          startSearch(fen, 16, true);
          return;
        }
        return finishAdaptive(adaptiveFirst.bestmove, false);
      }
      analysisMode = false;
      activeSearchFen = null;
      engineStateEl.textContent = "準備完了";
      if (!stale) {
        const m = searchMetrics;
        const evaluation = typeof m.score === "number"
          ? (m.score / 100).toFixed(2) + "（エンジン視点）"
          : String(m.score);
        analysisResultEl.textContent =
          `Bestmove: ${uciMove}\n` +
          `Depth: ${m.depth} / Side: ${m.side === "w" ? "白" : "黒"}\n` +
          `Nodes: ${m.nodes.toLocaleString()} / NPS: ${m.nps.toLocaleString()}\n` +
          `Time: ${m.time} ms\n` +
          `Evaluation: ${evaluation}\n` +
          (adaptiveStage === 3 && adaptiveFirst
            ? `適応型[${adaptiveMode === "move" ? "Move Agreement" : "Evaluation Stability"}]: 延長理由 ${adaptiveFirst.reasons.join(" / ")} → D16延長\n` +
              `D12 Bestmove: ${adaptiveFirst.bestmove} / D12評価: ${typeof adaptiveFirst.score === "number" ? (adaptiveFirst.score / 100).toFixed(2) : adaptiveFirst.score}\n` +
              (adaptiveProbe ? `D8プローブ: 候補差 ${adaptiveProbe.margin}cp / ${adaptiveProbe.nodes.toLocaleString()} nodes\n` : "") +
              `合計Nodes: ${(adaptiveFirst.nodes + (adaptiveProbe ? adaptiveProbe.nodes : 0) + m.nodes).toLocaleString()} / 合計Time: ${adaptiveFirst.time + (adaptiveProbe ? adaptiveProbe.time : 0) + m.time} ms\n`
            : "") +
          `Info: ${m.lastInfoLine || "—"}\n` +
          `History:\n${historySummary(searchHistory)}`;
        adaptiveStage = 0;
        adaptiveFirst = null;
        adaptiveProbe = null;
      }
      render();
      return;
    }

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
    // Keep the final search metrics on screen for the v0.3b benchmark.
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
    analysisMode = false;
    pendingSearch = null;
    adaptiveStage = 0;
    adaptiveFirst = null;
    adaptiveProbe = null;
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

  function readFenInput() {
    const fen = fenInputEl.value.trim();
    if (!fen) return null;
    const validation = new Chess().validate_fen(fen);
    if (!validation.valid) {
      analysisResultEl.textContent = "FENが不正です: " + validation.error;
      return null;
    }
    return fen;
  }

  loadFenEl.addEventListener("click", () => {
    if (engineBusy) return;
    const fen = readFenInput();
    if (!fen) {
      if (!fenInputEl.value.trim()) analysisResultEl.textContent = "FENを入力してください。";
      return;
    }
    searchEpoch += 1;
    game.load(fen);
    clearSelection();
    engineDepthEl.textContent = "待機中";
    engineEvalEl.textContent = "—";
    analysisResultEl.textContent = "局面を読み込みました。Analyzeで探索できます（着手は反映されません）。";
    render();
    setStatus(game.turn() === "w" ? "白の番です" : "黒の番です（Analyzeで探索、または白の手番まで進めてください）");
  });

  analyzeFenEl.addEventListener("click", () => {
    if (!engineReady || engineBusy) return;
    // Analyze the FEN in the input; with an empty input, analyze the board.
    const fen = fenInputEl.value.trim() ? readFenInput() : game.fen();
    if (!fen) return;
    analysisResultEl.textContent = "探索中…";
    startSearch(fen, Number(engineDepthSelect.value), true);
  });

  adaptiveFenEl.addEventListener("click", () => {
    if (!engineReady || engineBusy) return;
    const fen = fenInputEl.value.trim() ? readFenInput() : game.fen();
    if (!fen) return;
    adaptiveStage = 1;
    adaptiveFirst = null;
    adaptiveProbe = null;
    adaptiveMode = adaptiveModeSelect.value;
    analysisResultEl.textContent = "適応型: D12探索中…";
    startSearch(fen, 12, true);
  });

  render();
  initEngine();
})();
