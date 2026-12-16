# Research Status

最終更新: 2026-12-16 JST

## 現在の研究段階: D-10（自己対局の勝敗信号生成）

| 実験 | 状態 | 一行結論 | ステータス |
|---|---|---|---|
| D-10A | 完了 | 素材優勢12局で勝利経験0、buffer 392件全て0ラベル | OBSERVED |
| D-10B | 完了 | 千日手claim 10局の分類。両キング往復・大駒固定が7/10、1回訪問後の飢餓を識別 | OBSERVED / REPRODUCED（12/12再現） |
| D-10C | 完了 | MCTS符号・視点変換にバグなし。未訪問手飢餓の機構を特定 | OBSERVED |
| D-10E | 完了 | forced playoutsでチェック再訪問率2.4%→28.6%（32 sims）。親FPU系は逆効果 | OBSERVED |
| D-10F | 実行中 | A / C32 / C128 自己対局で勝敗信号生成を比較。完了後に記録追加 | UNVERIFIED |

## 原因モデル（現時点）

1. Policyの偏り: キング往復手にpriorが集中する — OBSERVED
2. 未訪問手の飢餓: 低prior候補が探索に到達できない — OBSERVED
3. 1回訪問後の飢餓: 負のQで再探索されなくなる — OBSERVED
4. Valueの識別不足: 素材差・攻めの継続性を評価に反映できない — HYPOTHESIS
   （対照信号では素材順位を学習できることは D-09 で OBSERVED）
5. 自己対局が勝敗信号を生成できない循環 — HYPOTHESIS（D-10A/Eと整合、
   D-10Fで検証中）

## チェックポイント

- ファイル名: `candidate_0001.pt`（GitHubにはアップロードしない）
- サイズ: 169182285 bytes
- SHA-256: `226fa5c2f4d7422679b3b6bfe07a9d2e153fc2d840d070b4b651b8501996bef7`
- 世代: 最初の学習世代。初期重み incumbent から自己対局8局（sims=32、
  replay 1506件）で100更新、seed=17。評価12局全て引き分けで昇格なし。
  以後の比較基準（immutable baseline）として固定。
- 対応実験: D-10A / D-10B / D-10C / D-10E / D-10F
- 保存場所: 実験担当（Muse）のローカル環境 `models/checkpoints/`
  （リポジトリの `.gitignore` で `*.pt` 除外。実体の共有が必要になった
  段階で GitHub Release 等を検討する）

## 研究原則

- 学習データはOMEGA自身の自己対局のみ。人間の棋譜・外部エンジンの
  最善手・ChatGPTの提案を学習教師に混ぜない。
- Stockfishは外部評価・検証用途に限る。
- 実験結果と仮説を区別し、主張にはステータス
  （OBSERVED / REPRODUCED / PROVEN / HYPOTHESIS / UNVERIFIED /
  REJECTED / INCONCLUSIVE）を付ける。
- 過去の実験結果を上書き・消去しない。訂正は追記として残す。
- `web/` は明示的許可なしに変更しない。
- 実験の採用・不採用は人間が判断する。mainへの直接pushはせず、
  ブランチ＋PR＋人間の承認を経る。
