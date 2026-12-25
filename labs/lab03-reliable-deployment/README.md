# Lab 3 · Reliable Application Deployment

> 可靠部署：接手一套 Notes 服務

## 學習目標

另一位工程師只拿到你的 repository 和 README，必須能在乾淨機器啟動 Notes，判斷一次故障影響了誰，並在原卷不可用時找回筆記。你的工作是設計部署、建立證據並完成交接。

## 先備條件

180 分鐘。已完成前兩個 Lab，能以 SQL、HTTP 和容器狀態交叉排錯。使用支援 Compose secrets、`up --wait` 的本機 Linux containers。下載 Lab 3 起始包，或在 repo 根目錄執行 `sh scripts/prepare.sh 3 work/lab3`。驗收從工作區根目錄執行。新建獨立 project，避免與 Lab 2 共用名稱、連接埠、資料或秘密。

提供 frontend/index.html、api/app.py、api/requirements.txt、postgres/init.sql、tests/ 和 worksheet.md。自行設計 Dockerfile、Nginx、Compose、備份、還原及擴充驗收。無須改寫應用功能。先把學習單複製為 experiment-report.md。

## 背景

單機環境包含靜態前端、Nginx Gateway、Notes API 與 PostgreSQL 17。靜態檔可由 Gateway 提供。由你決定映像、檔案邊界、啟動依賴與例外處理。只使用本機假資料。

| 編號 | 功能驗收 |
| --- | --- |
| FR-01 | 完成本機 secret 準備後，一個 Compose 命令啟動完整系統 |
| FR-02 | 瀏覽器開啟根頁能實際操作表單 |
| FR-03 | Nginx 轉發 /api/*，API 接到去掉 /api 前綴的路徑 |
| FR-04 | 使用者能新增、讀取、更新並在重整後讀到新內容 |
| FR-05 | 筆記存於 PostgreSQL，直接查詢可比對 |
| FR-06 | 能分開觀察程序存活和依賴就緒 |

| 編號 | 非功能驗收 |
| --- | --- |
| NFR-01 | Host 不需 Python、PostgreSQL 或 Nginx |
| NFR-02 | 應用相依套件與基礎映像固定明確版本，記錄實際映像識別 |
| NFR-03 | 替換容器或重建 stack，原卷中的資料仍在 |
| NFR-04 | API、DB 不發布 Host 埠，只有 Gateway 發布本機埠 |
| NFR-05 | DB 密碼只以授權的 Compose secret 提供，不入 Git、映像或一般環境變數 |
| NFR-06 | DB 中斷時依賴資料的請求有界地回 503，不外洩連線字串 |
| NFR-07 | DB 恢復後新請求成功，API 不需人工重啟 |
| NFR-08 | README 可讓他人部署、驗收、診斷、備份、還原與清理 |

公開介面沿用 Lab 2。API 監聽 8000，讀 DB_HOST、DB_PORT、DB_NAME、DB_USER 與 DB_PASSWORD_FILE。前端使用同源 /api/notes/代號，代號為英數、底線或連字號。PUT 傳送 JSON 字串欄位 content。GET 與 PUT 成功回 200 和 key、content。查無筆記回 404，格式錯誤回 400。/api/live 的 status 是 ok，/api/ready 的 status 是 ready，後者必須查得到必要資料表。

## 任務

### Milestone 1 · 可重現的首次部署（45 分鐘）

交付能滿足 FR-01 到 FR-06 的設計，標出映像、建置內容、唯讀設定、資料歸屬和依賴。基本模式須支援下列公開驗收入口。`--wait` 只保證服務正在運行或符合它宣告的健康檢查。命令成功後仍要驗證 Gateway 到 DB 的完整路徑。

```sh
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8080/
curl -fsS http://127.0.0.1:8080/api/live
curl -fsS http://127.0.0.1:8080/api/ready
```

三者都應是 HTTP 200。附瀏覽器新增、修改、重整後讀回的內容和 DB 查詢對照。輸入一筆包含引號與中文的文字。回傳頁面或 JSON 類型也要正確。

### Milestone 2 · 網路邊界與秘密（30 分鐘）

下表是直接連線的驗收條件。Host 只測已發布的 localhost 埠。其餘列以服務所處的網路命名空間，對目標實際監聽埠測試。允許表示雙方有連線路徑，不表示應用已授權操作。

| 來源 → 目標 | Gateway | API | DB |
| --- | --- | --- | --- |
| Host | 允許 | 阻擋 | 阻擋 |
| Gateway | 自己 | 允許 | 阻擋 |
| API | 允許 | 自己 | 允許 |
| DB | 阻擋 | 允許 | 自己 |

Gateway 只連 frontend，DB 只連 backend，API 跨兩者。需有實際網路成員、Host port bindings、名稱與 IP 的連線證據。先驗證探針本身能連上同網服務。名稱無法解析不足以證明 IP 不可達。若引擎額外提供直接路由，必須修正隔離並重測，不能僅憑 YAML 判定通過。

密碼由 `/run/secrets/` 下的檔案交給 API 與 DB，Gateway 無權取得。檢視建置 context、各層與歷史、Git 追蹤及日誌。禁止將值放入 COPY、ARG、ENV、版本控制或報告。Gateway 設定不可從容器修改。說明 Host 檔案權限與 Compose secrets 未提供的保護。

### Milestone 3 · 兩個環境，一份基底（25 分鐘）

提供 compose.yaml、compose.dev.yaml 與 compose.deploy.yaml。兩種覆寫檔只描述差異。列出兩種模式的實際啟動入口及合併後差異。

| 開發 | 部署 |
| --- | --- |
| 掛載程式碼、詳細日誌、開發伺服器或 reload | 程式碼在映像內、正式 WSGI、合理 restart policy |
| 只改同一行即可觀察新行為，不 rebuild | 修改 Host 檔案不改變既有服務，重建映像並更新容器才生效 |

提交原始與修改後的回應、Image ID、Container ID 與 Mounts，排除瀏覽器快取及連到另一個 project 的可能。實驗結束還原無關的測試變動。

### Milestone 4 · 注入故障並交代影響（35 分鐘）

每輪從可用基準與獨有筆記開始。先填預測，再注入一項故障。用 HTTP、狀態、時間戳與已遮蔽 logs 支持判斷。修復後重放相同請求，重讀原筆記，不能重新寫入來掩蓋資料遺失。

| 情境 | 通過條件 |
| --- | --- |
| DB 停止 | live 200，ready 和有效的筆記請求在 8 秒內回 503 |
| DB 恢復 | API 未被重啟，ready 回 200，舊值正確 |
| API 停止 | 靜態頁仍可讀，Gateway 回可解釋的 502 或 504 |
| API 重啟或替換 | 能再次轉發，記錄 upstream IP 改變的處理方式與限制 |
| 完整 stack 移除再建立 | 保留儲存物件，同鍵同值，容器識別已變 |
| 錯誤設定 | 能以 inspect 與日誌指出故障層、替代解釋及最小修正 |

### Milestone 5 · 從獨立備份復原（25 分鐘）

建立至少五筆內容各異的筆記。固定寫入邊界，使用 pg_dump 在 Host 保存可信備份。用獨立的 Compose project 和新資料卷還原，保留原始 project 與原卷。提交兩組 project、卷識別，以及**逐鍵逐值**的完整比較，包含少一筆、意外多一筆或同鍵值錯誤時如何判定失敗。說明如何避免覆寫來源、連回原 DB 或重複套用初始化 schema。只有檔案存在或筆數正確都不足以通過。

### Milestone 6 · 交接與獨立驗收（20 分鐘）

擴充 `tests/smoke-test.sh`。起始版只是一組 HTTP 基準。你要自動驗證可由程式判定的項目，遇到失敗須回非零、指出原因。涉及中斷與還原的測試須明確啟動，預設不停止服務、不刪資料。在新工作區由另一人或新的本機終端依 README 執行，收集下方十三項證據，不能把未驗證項目列為通過。

## 實驗

以同一時鐘記錄故障注入、第一次觀察異常、開始修復和第一次完整通過的時間。前兩者差值是偵測時間，後兩者差值是復原時間。另列抽樣間隔、服務不可用期間、資料損失、人工介入與未能量測的項目。若服務在下一次檢查前恢復，如實標記未捕捉。

## 概念題

- 為何 healthcheck 失敗與程序退出需要不同的反應？restart policy 能處理什麼？
- 若只檢查 DB 的連接埠或只看 running，哪種故障會被漏掉？
- 移除 Host 原始碼掛載對重現有何影響？API IP 改變時誰負責重新解析？
- 同一份卷被誤寫後，哪些證據能證明還有獨立復原途徑？

## 驗收測試

在工作區執行 `sh tests/smoke-test.sh`。預設為 http://127.0.0.1:8080，可將另一個 loopback URL 當第一個參數。它會新增並更新一筆測試筆記。以下清單每項都要有報告位置或測試輸出。

- [ ] Compose 基底、開發與部署設定可解析。
- [ ] 所有服務啟動且依賴可用。
- [ ] 瀏覽器可操作前端。
- [ ] Liveness 的 HTTP 與內容正確。
- [ ] Readiness 能反映 DB 與 schema 狀態。
- [ ] 能新增筆記並在 PostgreSQL 找到。
- [ ] 能讀取、更新並重讀相同鍵。
- [ ] 替換容器後仍保留資料。
- [ ] API、DB 都沒有發布 Host 埠。
- [ ] Gateway 與 DB 不共網且無法直接連線。
- [ ] DB 密碼未進入映像或 Git，附人工檢閱。
- [ ] 新專案與新卷還原成功，逐值相符。
- [ ] 獨立交接者能依 README 完成部署及驗證。

**清理**　交付前停止拋棄式測試服務。核對專案標籤與卷名，只清除自己已驗完且確定不再需要的還原副本。保留原卷、受保護備份與匹配的秘密。不要把它們打包提交。

## 交付成果

交 frontend/、api/、postgres/init.sql、nginx/nginx.conf、所需 Dockerfile、三份 Compose 檔、各 build context 的 .dockerignore、.gitignore、完整的 tests/ 目錄（含 smoke-test.sh、http.sh、notes.sh 和新增的測試）、scripts/backup.sh、scripts/restore.sh、README.md、experiment-report.md。附交接紀錄、風險與限制。此範圍是單機部署，沒有涵蓋多主機高可用性。

## 參考資料

- 設計後查 [Compose up](https://docs.docker.com/reference/cli/docker/compose/up/)、[Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/) 與 [Gateway modes](https://docs.docker.com/engine/network/port-publishing/)。
- 環境差異查 [Compose in production](https://docs.docker.com/compose/how-tos/production/)、[Gunicorn](https://flask.palletsprojects.com/en/stable/deploying/gunicorn/) 和 [Nginx proxy](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)。
- 復原前查 [PostgreSQL 17 備份](https://www.postgresql.org/docs/17/backup-dump.html) 與 [pg_restore](https://www.postgresql.org/docs/17/app-pgrestore.html)。
