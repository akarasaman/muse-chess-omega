# D-10A 素材優勢開始の自己対局で勝利信号は生まれるか

- 実施日: 2026-12-16 JST
- コード: main `98657aed8859ba07e11236c7f1a6a92d9e092f3e` 時点
- チェックポイント: candidate_0001.pt（SHA-256 `226fa5c2f4d7422679b3b6bfe07a9d2e153fc2d840d070b4b651b8501996bef7`）
- 条件: 6群（Q/R/QR × 白黒優勢）× seed1-2 = 12局、32 sims、
  max 80手、temperature_moves=4、診断用人工ラベル不使用
- 結論: 勝利経験0/12、buffer 392件全て0ラベル — OBSERVED
- 再現: raw/d10a.py（前半6局）と raw/d10a_resume.py（後半6局）。
  チェックポイント実体はリポジトリ外（research/checkpoints.md参照）
- 詳細: report.md / summary.json（raw/games.jsonlから再集計）
