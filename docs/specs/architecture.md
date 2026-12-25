# LearnDocker 架構

來源為使用者提供並於 2026-12-25 授權整理與補足的課程計畫及同輪網站與工程檢查範圍。細節修正與驗證見 [決策紀錄](../decisions/hands_on_course_decision.md)。

- ARCH-1　[教材](course.md)擁有課綱、說明、實驗表格和評量。[應用](application.md)提供可直接操作的程式與驗收介面。[網站](website.md)只讀取教材及可分發檔案，不執行學員的程式，也不接觸 Docker socket。[檢查](checks.md)在隔離環境驗證這些邊界。
- ARCH-2　教材以 `labs/lab01-container-fundamentals`、`labs/lab02-multi-container`、`labs/lab03-reliable-deployment` 為唯一來源。Lab 2 擁有共用 API 與 SQL，Lab 3 組裝時沿用；參考解答只保存差異。練習、下載及參考解答均使用同一份明確檔案清單。
- ARCH-3　`sh scripts/prepare.sh <1|2|3> <新目錄> [--solution]` 從 repo 產生可攜的獨立工作區，預設僅教材、starter、學習單與驗收工具。選用解答才套用相應差異。成功回傳 0，無效選項、已存在目的地、缺檔或複製錯誤回傳非零，不覆蓋既有學員資料。
- ARCH-4　端到端範例：從網站下載 Lab 2，解壓後按 GUIDE.md 先用 CLI 寫入並重建 DB，再轉 Compose，在同一工作區執行 `sh tests/smoke-test.sh`，保留 worksheet.md，最後清理該專案資源。只需本機 Linux 容器引擎、Compose、POSIX 工具與瀏覽器。網站建置與維護者測試依賴須分離。
