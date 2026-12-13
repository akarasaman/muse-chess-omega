
const game = new Chess();

const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const historyEl = document.getElementById("history");

let selected = null;
let thinking = false;
let searchInfo = { depth: 0, nodes: 0, score: 0 };

const MAX_DEPTH = 5;
const TIME_LIMIT = 1200;
const MATE = 100000;
const INF = 110000;

const glyph = {
  w: {k:"♔",q:"♕",r:"♖",b:"♗",n:"♘",p:"♙"},
  b: {k:"♚",q:"♛",r:"♜",b:"♝",n:"♞",p:"♟"}
};

const VALUE = {
  p: 100, n: 320, b: 335,
  r: 500, q: 950, k: 0
};

const tt = new Map();
const TT_LIMIT = 80000;

let deadline = 0;
let nodes = 0;
let killers = Array.from({length:80},()=>[]);
let historyTable = {};

const check = () => game.isCheck ? game.isCheck() : game.in_check();
const over = () => game.isGameOver ? game.isGameOver() : game.game_over();

function moveKey(m) {
  return m.from + m.to + (m.promotion || "");
}

function evaluate() {
  if (game.isCheckmate()) return -MATE;
  if (game.isDraw()) return 0;

  const board = game.board();
  let score = 0;
  let bishops = {w:0,b:0};

  for (let r=0;r<8;r++) {
    for (let c=0;c<8;c++) {
      const p = board[r][c];
      if (!p) continue;

      const color = p.color;
      const sign = color === "w" ? 1 : -1;
      const type = p.type;

      let positional = 0;
      const center =
        3.5 - Math.abs(3.5-c) +
        3.5 - Math.abs(3.5-r);

      if (type === "n") positional = center * 8;
      if (type === "b") {
        positional = center * 4;
        bishops[color]++;
      }
      if (type === "p") {
        const advance = color === "w" ? 6-r : r-1;
        positional = advance * 9;
        if (c >= 2 && c <= 5) positional += 8;
      }
      if (type === "r") positional = center * 1.5;
      if (type === "q") positional = center * 2;

      score += sign * (VALUE[type] + positional);
    }
  }

  if (bishops.w >= 2) score += 30;
  if (bishops.b >= 2) score -= 30;

  return game.turn() === "w" ? score : -score;
}

function checkTime() {
  nodes++;
  if ((nodes & 1023) === 0 && performance.now() > deadline) {
    throw new Error("SEARCH_TIMEOUT");
  }
}

function positionKey() {
  return game.fen();
}

function scoreMove(m, ttMove, ply) {
  const key = moveKey(m);

  if (key === ttMove) return 10000000;

  let score = 0;

  if (m.captured) {
    score += 1000000 +
      VALUE[m.captured] * 10 -
      VALUE[m.piece];
  }

  if (m.promotion) {
    score += 800000 + VALUE[m.promotion];
  }

  if (killers[ply]?.includes(key)) score += 500000;

  score += historyTable[key] || 0;

  return score;
}

function orderedMoves(moves, ttMove, ply) {
  return moves.sort((a,b) =>
    scoreMove(b,ttMove,ply) -
    scoreMove(a,ttMove,ply)
  );
}

function rememberKiller(move, ply) {
  const key = moveKey(move);
  if (!killers[ply]) killers[ply] = [];

  if (!killers[ply].includes(key)) {
    killers[ply].unshift(key);
    killers[ply] = killers[ply].slice(0,2);
  }
}

function quiescence(alpha,beta,ply) {
  checkTime();

  if (game.isCheckmate()) return -MATE + ply;
  if (game.isDraw()) return 0;

  const inCheck = check();

  let stand = -INF;

  if (!inCheck) {
    stand = evaluate();

    if (stand >= beta) return beta;
    if (stand > alpha) alpha = stand;
  }

  let moves = game.moves({verbose:true});

  if (!inCheck) {
    moves = moves.filter(m => m.captured || m.promotion);
  }

  moves = orderedMoves(moves,null,ply);

  for (const move of moves) {
    game.move(move);

    const score = -quiescence(-beta,-alpha,ply+1);

    game.undo();

    if (score >= beta) return beta;
    if (score > alpha) alpha = score;
  }

  return alpha;
}

function negamax(depth,alpha,beta,ply) {
  checkTime();

  if (game.isCheckmate()) return -MATE + ply;
  if (game.isDraw()) return 0;

  if (depth <= 0) {
    return quiescence(alpha,beta,ply);
  }

  const originalAlpha = alpha;
  const key = positionKey();

  const entry = tt.get(key);
  let ttMove = null;

  if (entry) {
    ttMove = entry.move;

    if (entry.depth >= depth) {
      if (entry.flag === "EXACT") return entry.score;
      if (entry.flag === "LOWER" && entry.score >= beta)
        return entry.score;
      if (entry.flag === "UPPER" && entry.score <= alpha)
        return entry.score;
    }
  }

  const moves = orderedMoves(
    game.moves({verbose:true}),
    ttMove,
    ply
  );

  if (!moves.length) return check() ? -MATE+ply : 0;

  let best = -INF;
  let bestMove = null;
  let first = true;

  for (const move of moves) {
    game.move(move);

    let score;

    if (first) {
      score = -negamax(
        depth-1,-beta,-alpha,ply+1
      );
      first = false;
    } else {
      score = -negamax(
        depth-1,-alpha-1,-alpha,ply+1
      );

      if (score > alpha && score < beta) {
        score = -negamax(
          depth-1,-beta,-alpha,ply+1
        );
      }
    }

    game.undo();

    if (score > best) {
      best = score;
      bestMove = moveKey(move);
    }

    if (score > alpha) alpha = score;

    if (alpha >= beta) {
      if (!move.captured) {
        rememberKiller(move,ply);
        historyTable[moveKey(move)] =
          Math.min(100000,(historyTable[moveKey(move)]||0)+depth*depth);
      }
      break;
    }
  }

  let flag = "EXACT";

  if (best <= originalAlpha) flag = "UPPER";
  else if (best >= beta) flag = "LOWER";

  if (tt.size >= TT_LIMIT) tt.clear();

  tt.set(key,{
    depth,
    score:best,
    flag,
    move:bestMove
  });

  return best;
}

function findBestMove() {
  deadline = performance.now() + TIME_LIMIT;
  nodes = 0;
  killers = Array.from({length:80},()=>[]);
  historyTable = {};

  let bestMove = null;
  let bestScore = 0;
  let completedDepth = 0;

  for (let depth=1;depth<=MAX_DEPTH;depth++) {
    try {
      const moves = orderedMoves(
        game.moves({verbose:true}),
        null,
        0
      );

      let localMove = null;
      let localScore = -INF;
      let alpha = -INF;

      for (const move of moves) {
        game.move(move);

        const score = -negamax(
          depth-1,-INF,-alpha,1
        );

        game.undo();

        if (score > localScore) {
          localScore = score;
          localMove = {
            from:move.from,
            to:move.to,
            promotion:move.promotion
          };
        }

        if (score > alpha) alpha = score;
      }

      if (localMove) {
        bestMove = localMove;
        bestScore = localScore;
        completedDepth = depth;
      }

      searchInfo = {
        depth:completedDepth,
        nodes,
        score:bestScore
      };

    } catch(e) {
      if (e.message !== "SEARCH_TIMEOUT") throw e;
      break;
    }
  }

  return bestMove;
}

function render() {
  boardEl.innerHTML = "";

  const files = "abcdefgh";

  for (let rank=8;rank>=1;rank--) {
    for (let f=0;f<8;f++) {
      const square = files[f]+rank;
      const el = document.createElement("button");

      el.className =
        "square "+
        ((rank+f)%2===0?"light":"dark")+
        (selected===square?" selected":"");

      el.dataset.square = square;

      const piece = game.get(square);

      if (piece) {
        const span = document.createElement("span");
        span.className = "piece";
        span.textContent = glyph[piece.color][piece.type];
        el.appendChild(span);
      }

      el.disabled = thinking || game.turn() !== "w";
      el.addEventListener("click",()=>clickSquare(square));

      boardEl.appendChild(el);
    }
  }

  const turn = game.turn()==="w"?"White":"Black";

  let status = game.isCheckmate()
    ? "Checkmate"
    : game.isDraw()
      ? "Draw"
      : turn+" to move";

  if (!over() && check()) status += " · Check";
  if (thinking) status = "MUSE-CHESS Ω thinking...";

  statusEl.textContent = status;

  historyEl.innerHTML = "";

  game.history().forEach((move,i)=>{
    const li = document.createElement("li");
    li.textContent = `${Math.floor(i/2)+1}. ${move}`;
    historyEl.appendChild(li);
  });

  const info = document.getElementById("engineInfo");

  if (info) {
    info.textContent =
      `Depth: ${searchInfo.depth} | Nodes: ${searchInfo.nodes} | Score: ${(searchInfo.score/100).toFixed(2)}`;
  }
}

function clickSquare(square) {
  if (thinking || over() || game.turn()!=="w") return;

  if (!selected) {
    const p = game.get(square);
    if (p && p.color==="w") selected=square;
  } else {
    const result = game.move({
      from:selected,
      to:square,
      promotion:"q"
    });

    if (!result) {
      const p = game.get(square);
      selected = p && p.color==="w" ? square : null;
    } else {
      selected=null;
      render();
      setTimeout(engineTurn,100);
      return;
    }
  }

  render();
}

function engineTurn() {
  if (over() || game.turn()!=="b") return;

  thinking=true;
  render();

  setTimeout(()=>{
    try {
      const move = findBestMove();

      if (move && !over()) {
        game.move(move);
      }

    } catch(e) {
      console.error("Engine error:",e);
    }

    thinking=false;
    render();
  },30);
}

document.getElementById("reset").addEventListener("click",()=>{
  if (thinking) return;

  game.reset();
  selected=null;
  searchInfo={depth:0,nodes:0,score:0};
  tt.clear();
  render();
});

document.getElementById("undo").addEventListener("click",()=>{
  if (thinking) return;

  if (game.history().length) game.undo();
  if (game.turn()==="b") game.undo();

  selected=null;
  render();
});

render();
