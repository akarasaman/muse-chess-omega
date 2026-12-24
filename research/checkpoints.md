# Checkpoints

実体はGit管理に入れない。hashとメタデータで同一性を保証する。

## candidate_0001.pt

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

