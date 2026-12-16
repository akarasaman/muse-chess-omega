# D-10B 千日手claim 10局の反復パターン分類

- 実施日: 2026-12-16 JST
- コード: main `98657aed8859ba07e11236c7f1a6a92d9e092f3e` 時点
- チェックポイント: candidate_0001.pt（SHA-256 `226fa5c2f4d7422679b3b6bfe07a9d2e153fc2d840d070b4b651b8501996bef7`）
- 条件: D-10Aと同一seed・同一設定で再現し、最終サイクルを分類
- 結論: 両キング往復・大駒固定7/10、チェック候補84手中
  訪問0回26・1回56・2回以上2（1回訪問後の飢餓）— OBSERVED / REPRODUCED
- 再現: raw/d10b_classify.py <group_index>（0-5）
- 詳細: report.md / summary.json（raw/group*.jsonlから再集計）
