# 教學用程式與驗收

從使用者的三個 Lab、API 與部署需求整理。HTTP 回傳 JSON，教學資料只限本機假資料。路徑中 key 是單一非空路徑段。

- APP-1　Lab 1 提供 Flask 程式，聆聽 0.0.0.0:8000。`GET / -> {message: str, hostname: str, pid: int}`，預設 Hello Docker，可用 APP_MESSAGE 覆寫。`GET /live -> {status: "ok"}`。只有 Python 直接作為初始程序且無 init 時才要求 PID 1。
- APP-2　Lab 2、3 共用 PostgreSQL 17 的 `notes(key TEXT PRIMARY KEY, content TEXT NOT NULL)`。`PUT /notes/<key>` 接受 `{content: str}`，新增或原子更新，`GET /notes/<key>` 讀回，成功皆 200 與 `{key: str, content: str}`。非法 JSON、缺欄、非字串或無法存入 PostgreSQL text 的 NUL 回 400，查無資料回 404。
- APP-3　`GET /live` 不依賴 DB。`GET /ready` 必須實際查詢必要欄位。DB 失聯、驗證或表格失敗時，ready 與依賴 DB 的合法請求於有限等待後回 503，不暴露連線資訊。DB 恢復後新請求可成功，不需重啟 API。透過 DB_HOST、DB_PORT、DB_NAME、DB_USER 與 DB_PASSWORD 或 DB_PASSWORD_FILE（優先）設定。Lab 3 密碼僅透過授權的 secret 檔案提供。
- APP-4　Lab 3 提供靜態網頁，可用同源 `/api/` 增改讀，能辨識失敗並安全顯示文字。參考部署只有 Nginx gateway 向 loopback 發布，gateway ↔ api ↔ db 分屬兩網，gateway 和 db 不共享網路。設定唯讀、持久卷、版本固定、部署 WSGI 與開發 reload 分離。
- APP-5　各工作區 `sh tests/smoke-test.sh [本機 URL]` 對運行中的應用驗收，預設 http://127.0.0.1:8080；不接受任意遠端或無效目標，錯誤須非零。Lab 3 另由學員擴充驗收。還原只針對獨立新專案新卷，不能破壞原始資料。
- APP-6　範例：PUT test 寫入 Hello Compose，GET 同值；停止 DB 後 live 200、ready 503，恢復後讀到原值。再從獨立還原卷比對完整資料。
