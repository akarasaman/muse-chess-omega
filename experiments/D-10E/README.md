# D-10E 探索カバレッジ A/B/C/D

- 実施日: 2026-12-16 JST
- コード: **未push**（base main `98657aed8859ba07e11236c7f1a6a92d9e092f3e`）。
  実験時点のコードは raw/unpushed_code.patch と summary.json の
  code_file_hashes で再構成できる。コード変更自体のPRは別途判断する。
- チェックポイント: candidate_0001.pt（SHA-256 `226fa5c2f4d7422679b3b6bfe07a9d2e153fc2d840d070b4b651b8501996bef7`）
- 条件: D-10B最終サイクル優勢33局面・チェック候補84手、paired seed、
  32 sims主条件＋128 sims感度確認、再学習なし
- 結論: forced playoutsで再訪問率2.4%→28.6%（32 sims）。
  親FPU系は逆効果 — OBSERVED。勝敗信号への効果は D-10F で検証中（UNVERIFIED）
- Stockfish D12は客観的有効性のyardstickのみで、学習教師には不使用
- 再現: raw/d10e.py <arm>（要チェックポイント実体とpatch適用）
- 詳細: report.md / summary.json / raw/
