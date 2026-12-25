# Lab 2 · Multi-Container Architecture

> 多容器架構：從手動部署到 Compose

## 學習目標

讓兩個容器合作儲存一則筆記。先親手建立網路、資料卷與服務，再看 Compose 代管了哪些物件。能用網路、SQL 與 HTTP 三種證據判斷服務卡在哪一層。

- 分開測量資料存續、掛載遮蔽、DNS、路由和連接埠發布。
- 不靠 Compose 部署一次 Notes，重建 PostgreSQL 後仍能讀到舊值。
- 用同樣的對外契約驗收 Compose，再分辨啟動依賴與運行期間的故障恢復。

## 先備條件

150 分鐘。完成 Lab 1，釋放 8080。下載 Lab 2 起始包，或在 repo 根目錄執行 `sh scripts/prepare.sh 2 work/lab2`。以下從工作區根目錄操作。確認 api/、db/、.env.example、compose.yaml、tests/ 齊全。先複製 worksheet.md 為 experiments.md。初期只讀 api/app.py 和 db/init.sql，Task 4 才打開 Compose scaffold。

用本機測試引擎，確認 ld2 前綴的容器、映像、網路和資料卷沒有被使用。若有衝突，整組換名。每個測試容器都要有資源限制。DB 以外可用 `--memory=192m --cpus=0.5`，DB 用 `--memory=384m --cpus=1`。以下只用假資料。

## 背景

提供的 Notes API 已有 Dockerfile。預設聆聽 8000，每次請求重新連線。環境變數為 DB_HOST、DB_PORT、DB_NAME、DB_USER、DB_PASSWORD。設定 DB_PASSWORD_FILE 時優先讀取該檔，檔案不可讀會失敗。PostgreSQL 17 的 notes 表用 key 作文字主鍵，content 是不可為 NULL 的文字。

| 介面 | 合約 |
| --- | --- |
| GET /live | HTTP 處理程序可用時 200，status 為 ok |
| GET /ready | DB 登入及必要欄位可查才回 200，status 為 ready，否則 503 |
| PUT /notes/test | JSON 的 content 必須是字串，200 新增或覆寫，格式錯誤 400 |
| GET /notes/test | 200 回傳 key 和 content，查無資料 404 |
| 需要 DB 的有效請求 | DB 不可用時 503，恢復後重試 |

## 任務

### Task 1 · 資料會留在哪裡（25 分鐘）

先填三欄四列預測。使用同一個 Ubuntu 映像和相同內容，僅改變 /data 的來源。工作區路徑請避免逗號。先確定 bind-data 不存在。

```sh
mkdir bind-data
docker volume create ld2-files
docker run -d --name ld2-layer --memory=128m --cpus=0.5 ubuntu:24.04 sleep infinity
docker run -d --name ld2-volume --memory=128m --cpus=0.5 --mount type=volume,src=ld2-files,dst=/data ubuntu:24.04 sleep infinity
docker run -d --name ld2-bind --memory=128m --cpus=0.5 --mount "type=bind,src=$PWD/bind-data,dst=/data" ubuntu:24.04 sleep infinity
for c in ld2-layer ld2-volume ld2-bind; do
  docker exec "$c" sh -c 'mkdir -p /data && echo first > /data/test.txt'
  docker inspect -f '{{json .Mounts}}' "$c"
done
```

1. stop → start 原容器，逐個 `docker exec 名稱 cat /data/test.txt`。
2. 移除三個容器，找出仍可直接觀察的儲存物件。沒有可讀對象時記「無容器」，不要把它當成檔案已遺失。
3. 僅重做上面的三個 run，不再寫檔。讀取相同路徑。
4. 用新名字再開三個容器，掛載條件相同，各寫入 second。回第一組讀取。以 `docker volume inspect ld2-files`、Host 目錄和 Mounts 佐證。

**遮蔽對照**　在新建的 mask-demo/ 內只放一份 Dockerfile，先建置內含 /data/origin 的映像。用同一映像分別測無掛載、空目錄、唯讀。最後一次寫入預期失敗，保留錯誤，另開無掛載容器再讀一次。

```sh
mkdir mask-demo mask-empty
printf '%s\n' 'FROM ubuntu:24.04' 'RUN mkdir /data && echo image > /data/origin' > mask-demo/Dockerfile
docker build -t ld2-mask:local mask-demo
docker run --rm --memory=128m --cpus=0.5 ld2-mask:local cat /data/origin
docker run --rm --memory=128m --cpus=0.5 -v "$PWD/mask-empty:/data" ld2-mask:local ls -la /data
docker run --rm --memory=128m --cpus=0.5 -v "$PWD/mask-empty:/data:ro" ld2-mask:local touch /data/check
```

### Task 2 · 名稱能解析就能連線嗎（25 分鐘）

拓撲起點如下。先畫出預測可達的邊，再以名稱和實際 IP 分別驗證。避免 HTTP proxy 代理這些本機請求。

```text
ld2-a ── ld2-net-a ── ld2-web:80
ld2-b ── ld2-net-b（internal）
Host  ── 127.0.0.1:8080 （起初未發布）
```

```sh
docker network create ld2-net-a
docker network create --internal ld2-net-b
docker run -d --name ld2-web --memory=128m --cpus=0.5 --network ld2-net-a nginx:1.29.6-alpine
docker run -d --name ld2-a --memory=64m --cpus=0.5 --network ld2-net-a --entrypoint sleep curlimages/curl:8.18.0 3600
docker run -d --name ld2-b --memory=64m --cpus=0.5 --network ld2-net-b --entrypoint sleep curlimages/curl:8.18.0 3600
docker network inspect ld2-net-a ld2-net-b
webip=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' ld2-web)
docker exec ld2-a curl --noproxy '*' -fsSI --max-time 3 http://ld2-web
docker exec ld2-a curl --noproxy '*' -fsSI --max-time 3 "http://$webip"
```

B 的初始網路使用 internal，排除經預設路由繞出的可能。選做對照時，只把 B 的網路換成普通 bridge，記錄平台差異。有些桌面引擎允許跨網路 IP 直連，解析失敗不能證明連線被阻擋。

把上兩行的 ld2-a 換成 ld2-b。不要合併兩種錯誤。記錄 curl 的結束碼、解析訊息與逾時。再做 `docker network connect ld2-net-a ld2-b`，重跑兩次請求與 inspect。

在 Host 對 `curl --noproxy '*' -I --max-time 3 http://127.0.0.1:8080` 做前測。只重建 ld2-web，在映像名稱前加 `-p 127.0.0.1:8080:80`，再做後測。不要沿用舊 IP。此測試只針對 localhost 的發布路徑。完成後移除自己建立的 ld2-web、ld2-a、ld2-b，釋放 8080。

### Task 3 · 用 CLI 部署 Notes（30 分鐘）

本階段禁止使用 Compose。先把「物件、建立命令、誰使用它、如何驗證」填進 manual-deployment.md。下列片段示範 DB 的輸入邊界，其餘參數由你組合。

```sh
docker network create ld2-app
docker volume create ld2-pg
(umask 077; set -C; printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env)
export DB_PASSWORD=$(sed -n 's/^DB_PASSWORD=//p' .env)
export POSTGRES_PASSWORD="$DB_PASSWORD"
docker run -d --name ld2-db --network ld2-app --network-alias db --memory=384m --cpus=1 \
  -e POSTGRES_USER=notes -e POSTGRES_DB=notes -e POSTGRES_PASSWORD \
  -v ld2-pg:/var/lib/postgresql/data -v "$PWD/db/init.sql:/docker-entrypoint-initdb.d/01.sql:ro" \
  postgres:17.9-bookworm
```

DB 首次初始化需要時間。用 `docker logs ld2-db` 和下列 TCP 查詢確認。只有空的資料目錄會執行初始化腳本，改 SQL 或 .env 後重啟並不會重設舊卷。

```sh
docker exec ld2-db sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" psql -h 127.0.0.1 -U notes -d notes -c "SELECT key, content FROM notes LIMIT 0"'
docker build -t ld2-api:local api
```

自行寫 `docker run`，命名 ld2-api，使用 ld2-app、DB_HOST=db、DB_PORT=5432、DB_NAME=notes、DB_USER=notes、`-e DB_PASSWORD`、`--init` 與資源限制。只發布 `127.0.0.1:8080:8000`。在 /ready 成功後執行下方驗收，寫入 test。

只移除 ld2-db，使用相同命令及 ld2-pg 重建。等 /ready 恢復後，**先 GET，不能先 PUT**。比對值與 DB 新舊 ID，記下 API 是否需要重啟。

**銜接練習**　先試一次只讀檔授權與匯出。只檢查檔案能否讀，禁止印出密碼。此處先將拋棄式測試文字交給單一容器，Lab 3 改成 Compose secrets。備份只存本機。

```sh
(umask 077; set -C; printf 'practice' > .practice-secret)
docker run --rm --network none --memory=64m --cpus=0.5 -v "$PWD/.practice-secret:/run/secrets/demo:ro" ubuntu:24.04 test -s /run/secrets/demo
(umask 077; set -C; docker exec ld2-db pg_dump -U notes -d notes -Fc > practice.dump)
docker exec -i ld2-db pg_restore -l < practice.dump
```

列出 archive 目錄能證明筆記可讀回來嗎？記下還缺的驗證。移除這兩個手動容器，保留原卷。`unset POSTGRES_PASSWORD DB_PASSWORD`，避免 shell 值蓋過 Compose 的 .env。

### Task 4 · 將操作轉為宣告（30 分鐘）

打開 compose.yaml，保留服務名 api、db，沿用 Task 3 的合約與 .env。先自行填表再實作。讓兩個服務共用自訂 appnet，資料卷 pgdata 由本次 Compose project 管理，不要拿手動卷充當新環境。名稱請用 project 隔離，避免固定 container_name。

| CLI 輸入 | 對照的 Compose 欄位 |
| --- | --- |
| docker build、映像標籤 | build、image |
| -p、-e | ports、environment |
| -v、--network | volumes、networks |
| --restart、--init | restart、init |
| --memory、--cpus | mem_limit、cpus |

使用新的 project 名稱並在本 Lab 保留。用 `docker compose config -q` 檢查語法。若要閱讀展開結果，只在本機看，密碼會出現在設定、環境與 inspect，不要附原文。

```sh
export COMPOSE_PROJECT_NAME=ld2notes
docker compose config -q
docker compose up -d --build
docker compose ps
docker compose logs --tail=15
docker network ls
docker volume ls
```

等 /ready 成功，重跑 Task 3 的驗收。在 `stop → start → restart → down → up -d` 每個節點記錄容器 ID、網路、卷與舊筆記。重建後第一個操作仍然是 GET。保留 .env，禁止使用全域 prune。

### Task 5 · 已啟動和已就緒的間隔（25 分鐘）

為 DB 補上 healthcheck，透過 127.0.0.1 的 TCP 登入並查表。命令要在容器內才展開的 $ 請用 $$。間隔 2 秒、逾時 3 秒、20 次重試。為 API 加 /ready 健康檢查。先用 `depends_on` 的 service_started，再預測 service_healthy 會改變哪個時間點。

測量工具需要已建置的 api、db、DB 的 POSTGRES_PASSWORD 環境變數、notes 使用者與資料庫、標準 8080 或 LAB_PORT 指定的發布埠。先正常啟動並完成初次寫入，接著保留卷做六次啟動。

```sh
docker compose down
sh tests/measure.sh started > started.csv
sh tests/measure.sh healthy > healthy.csv
cat started.csv healthy.csv
```

工具每輪額外延遲 DB 入口 10 秒，僅切換依賴條件。每輪以 down 結束，不刪卷。比較每輪 `sql_ok - db_start` 和 `ready_ok - api_start`，再取各組中位數。若偵測逾時，先保存 ps 與 logs，再 down。不要把未測到的 503 補成有測到。

最後在自己的設定啟用 service_healthy，正常啟動所有服務，記錄 api ID 與 RestartCount。只停止 db，比較 /live、/ready、讀取筆記與容器狀態。重啟 db 而不重啟 api，再比對同一組數據。

### Task 6 · 多服務診斷（15 分鐘）

在拋棄式新 project、不同埠和全新卷進行，每次只引入一個錯誤。先推測症狀，選一個主要證據，再寫最小修復。用原請求重測。

| 偏差 | 要排除的混淆 |
| --- | --- |
| API 將 DB_HOST 改成 localhost | 名稱解析與網路命名空間 |
| API 和 DB 只接不同網路 | 服務確實在跑，但沒有共用路徑 |
| 只改 API 密碼 | 驗證失敗與連線被拒 |
| 將卷掛在錯誤路徑 | 比對 PGDATA、實際 Mounts 和重建前後值 |
| 健康檢查指向錯誤埠 | 查 Health.Log，另用正確埠查 SQL |

## 實驗

CSV 以 Host Unix 秒記錄每輪首次觀察到 DB running、SQL 成功、API running、/ready 200 及是否看到 503。輪詢含 Docker 命令成本，每輪至少睡 0.4 秒，整秒時間戳可能相同甚至觀測順序反轉。記錄抽樣限制、初始化狀態、卷識別與實際版本。用控制組和 API 的 HTTP 補強判斷。

## 概念題

1. 哪種儲存能直接由 Host 管理？第二個容器如何看到相同內容？掛載後影像裡的檔案去哪了？唯讀限制誰的寫入？
2. 同網路必須發布埠嗎？名稱如何解析？多網路連接改變了哪些可達的邊？寫死 IP 會在哪種操作後失效？
3. 如何把每個 manual 指令對應到 Compose 實際建立的物件？為何同一份設定換 project 後像是空資料庫？
4. 容器存活、SQL 能執行、API 能服務三者有何不同？DB 中途停止時，依賴條件會重啟 API 嗎？用什麼證據判斷？

## 驗收測試

從本機查 /live、/ready。接著 PUT 和 GET 都應回 200 與相同的 key、content。smoke 會另外建立一筆帶唯一代號的測試筆記，並覆寫、重讀和比對 JSON。保留 test 作為持久化對照。

```sh
curl -fsS http://127.0.0.1:8080/live
curl -fsS http://127.0.0.1:8080/ready
curl -fsS -X PUT http://127.0.0.1:8080/notes/test -H 'Content-Type: application/json' -d '{"content":"Hello Compose"}'
curl -fsS http://127.0.0.1:8080/notes/test
sh tests/smoke-test.sh
```

**清理**　先核對 `docker compose ls` 與 `docker compose ps -a`。對本次 project 做 `docker compose down`，保留資料。確定所有證據都已保存且不再需要該卷才用相同專案的 `down -v`。分別清理故障測試專案。只刪除自己建立的 ld2-layer、ld2-volume、ld2-bind 和副本，移除不用的 ld2-net-a、ld2-net-b、ld2-app、ld2-mask:local、ld2-api:local。確認資料無用後才刪 ld2-files、ld2-pg 及自建測試目錄。妥善保管或銷毀練習密碼與 dump。`unset COMPOSE_PROJECT_NAME LAB_PORT` 後再開始 Lab 3。

## 交付成果

保留 api/、db/init.sql、compose.yaml、.env.example 和完整的 tests/ 目錄，附 manual-deployment.md、experiments.md、兩份 CSV 與 fault-report.md。移除所有憑證與完整 inspect 輸出。每個故障要有可反駁的假設與驗證，不只給修好後的 YAML。

## 參考資料

- Task 1 [Storage](https://docs.docker.com/engine/storage/) 與 [Bind mounts](https://docs.docker.com/engine/storage/bind-mounts/)。
- Task 2 [Bridge networking](https://docs.docker.com/engine/network/drivers/bridge/) 與 [internal](https://docs.docker.com/reference/cli/docker/network/create/#network-internal-mode---internal)。
- Task 3 [PostgreSQL 官方映像初始化](https://github.com/docker-library/docs/blob/master/postgres/README.md)。
- Task 4 [Compose application model](https://docs.docker.com/compose/intro/compose-application-model/)。
- Task 5 [Startup order](https://docs.docker.com/compose/how-tos/startup-order/)。
