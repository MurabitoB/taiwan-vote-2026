# 2026 九合一開票紀錄

2026/11/28 臺灣地方選舉（22 縣市長＋221 個縣市議員選區）的開票過程存檔。

- 網頁：https://murabitob.github.io/taiwan-vote-2026/
- `web/`：網站原始碼（Svelte 5 + Tailwind，報紙版面），GitHub Actions 建置後部署
- `web/public/data/results.json`：最終結果（中選會），含當選註記、各電視台最後票數
- `web/public/data/history/<選區id>.json`：每次數字變動的快照（中選會、TVBS、三立、東森、華視）
- `web/public/data/history-mayor.csv`、`web/public/data/history-council.csv`：同上，CSV 格式（UTF-8 BOM）

## 資料來源

- 中選會開票網站 https://vote.cec.gov.tw/2026-local/ （每分鐘抓取）
- 電視台票數：自由時報（TVBS、三立）、聯合新聞網（東森、華視）的開票頁（每 30 秒抓取）

記錄自 2026/11/28 17:49（臺北時間）開始，只在數字有變動時存一筆。電視台票數為各台自行計票，過程中常有倒退或誤植，請以中選會公告為準。

`scripts/export.py` 從開票期間運作的服務匯出這些檔案。

地圖圖資：內政部國土測繪中心，經 [taiwan-atlas](https://github.com/dkaoster/taiwan-atlas)（MIT）轉為 TopoJSON。

本機開發：`cd web && npm ci && npm run dev`

## 參選人刑事紀錄對照

`scripts/records.py` 下載台灣前進「[2026 台灣政治人物刑事紀錄圖鑑](https://council2026.taiwangogo.tw/)」（CC BY 4.0）的公開資料，與中選會最終結果對照，輸出 `web/public/data/records.json`，網站的「前科對照」頁使用這份資料。列名不代表有前科，判決狀態以判決書為準。

## 四年對照（2022 → 2026）

`#/四年對照` 頁與各縣市頁的「與 2022 年比較」區塊。

- `scripts/fetch_2022.py`：從[中選會選舉資料庫](https://db.cec.gov.tw/)下載 2022 年九合一正式結果（縣市長含各鄉鎮市區、議員含各選區與涵蓋鄉鎮），輸出 `web/public/data/y2022.json`。原始檔快取在 `scripts/.cache-2022/`。
- `scripts/compare.py`：與 2026 結果對照，輸出 `web/public/data/compare.json`：
  - 縣市長政黨輪替、藍綠差距（國民黨得票率減民進黨）變化，到鄉鎮市區層級
  - 議員各黨席次與得票率增減（全國、各縣市）
  - 2022 年當選議員的去向（連任、落選、未再選、轉戰縣市長），以姓名在同一縣市內比對
  - 選區範圍與名額變動（兩屆涵蓋鄉鎮相同的選區才配對）
- 限制：同名同姓或改名可能誤判；2022 當選人不等於投票前的現任（任內出缺、補選未區分）；2026 投票率尚未公布，未比較。
