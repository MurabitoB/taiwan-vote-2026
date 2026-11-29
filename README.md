# 2026 九合一開票紀錄

2026/11/28 臺灣地方選舉（22 縣市長＋221 個縣市議員選區）的開票過程存檔。

- 網頁：https://murabitob.github.io/taiwan-vote-2026/
- `data/results.json`：最終結果（中選會），含當選註記、各電視台最後票數
- `data/history/<選區id>.json`：每次數字變動的快照（中選會、TVBS、三立、東森、華視）
- `data/history-mayor.csv`、`data/history-council.csv`：同上，CSV 格式（UTF-8 BOM）

## 資料來源

- 中選會開票網站 https://vote.cec.gov.tw/2026-local/ （每分鐘抓取）
- 電視台票數：自由時報（TVBS、三立）、聯合新聞網（東森、華視）的開票頁（每 30 秒抓取）

記錄自 2026/11/28 17:49（臺北時間）開始，只在數字有變動時存一筆。電視台票數為各台自行計票，過程中常有倒退或誤植，請以中選會公告為準。

`scripts/export.py` 從開票期間運作的服務匯出這些檔案。
