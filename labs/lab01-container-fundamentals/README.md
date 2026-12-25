# Lab 1 · Container Fundamentals

> 容器基礎：從程序到映像

## 學習目標

留下同一份檔案，讓它經歷停止、重啟與替換。用觀察證明資料跟著哪個物件走。接著把提供的 HTTP 程式封裝成 Image，量出一次程式修改究竟讓哪些建置步驟重跑。

- 分辨 Image、Container、Process、可寫層與核心的關係。
- 以 Docker CLI 查生命週期、隔離範圍、資源與連接埠。
- 自行寫 Dockerfile，分辨建置設定、執行設定和快取相依性，能從症狀追查故障。

## 先備條件

120 分鐘。先完成環境檢查。從本站下載 Lab 1 起始包並解壓，或在 repo 根目錄執行 `sh scripts/prepare.sh 1 work/lab1`。以下所有 Host 指令都在工作區根目錄執行，應看見 app.py、requirements.txt、worksheet.md 和 tests/。開兩個終端機，在兩邊都切到這個目錄。先複製 `worksheet.md` 為 `observations.md`，把故障段落另存 `fault-report.md`。

使用本機 Linux containers、預設隔離、空的 8080–8083。以 `docker ps -a` 和 `docker image ls` 確認 lab1 開頭的名稱與 docker-lab1 標籤可用。已有同名資源就換前綴，記下對應。全程不使用 Compose。

## 背景

把一次執行拆成三個可追蹤的身分。映像以內容識別，標籤可移動；容器有自己的 ID；程序有啟動時間與 PID。數字再次出現可能是重用。要證明「同一個」，先指出你追的是哪個身分。

每題先寫會發生什麼、什麼結果能推翻它，再打指令。遇到預測錯誤，保留原答案並追加解釋。

## 任務

### Task 1 · 檔案跟著誰走（20 分鐘）

在終端機 A 建立一個有名字的容器。

```sh
docker run -it --name lab1 --memory=128m --cpus=0.5 ubuntu:24.04 bash
```

在容器的 bash 中執行以下三行，讓這個 shell 保持運行。

```sh
echo 'persistent?' > /experiment.txt
hostname
echo $$
```

在 B 取得基準。每次變更前後都留同一組證據。`docker diff` 的 A、C、D 代表新增、變更與刪除，留意與目標無關的 shell 歷史紀錄。

```sh
docker inspect -f '{{.Id}} {{.Image}} {{.State.Status}} {{.State.StartedAt}}' lab1
docker diff lab1
docker exec lab1 cat /experiment.txt
```

依序比較四種操作，每次只動一個條件。

1. `docker stop lab1`。先嘗試 exec，保存錯誤。再以 `docker start lab1` 啟動，重新測量。
2. 對正在執行的同一容器做 `docker restart lab1`。
3. 保留 lab1，從相同 Image 平行啟動 lab1-peer，改用 `-dit` 讓 bash 留在背景。兩個都測。
4. 保存舊 ID 和 diff 後，停止並移除 lab1，用相同名稱、相同 Image 及 `-dit` 建立替代品，不重做寫檔。若 shell 已退出，先查 `docker ps -a`。

記錄「找不到檔案」和「容器沒有執行」各自的訊息。兩者能支持同一個結論嗎？

### Task 2 · 看得見與用得了（15 分鐘）

讓 lab1 和 lab1-peer 同時運作。用 `docker exec` 在其中一個建立 `/only-here`，在另一個主動找它。以同一張表記錄兩邊的結果。

```sh
docker exec lab1 sh -c 'hostname; uname -r; cat /proc/1/comm; ls -d /proc/[0-9]*; cat /proc/net/dev'
docker inspect -f '{{.HostConfig.Memory}} {{.HostConfig.NanoCpus}}' lab1
docker stats --no-stream lab1 lab1-peer
docker run -dit --name lab1-limited --memory=256m --cpus=0.5 ubuntu:24.04 bash
```

比較 lab1-limited 與原本 128 MiB、0.5 CPU 的容器，再用 `docker update --memory=128m --memory-swap=256m lab1-limited` 改回限制。記下 Memory 位元組和 NanoCpus，區分上限與當下用量。沒有 ps 時讀 /proc 即可，無須安裝套件或故意耗盡記憶體。

用 namespace 解釋程序的可見範圍，用 cgroup 解釋限額。相同介面名稱不足以證明共享網路。比對 Host 與兩個容器的 `uname -r`。macOS 與 Windows 上再指出 Linux VM 的位置。

### Task 3 · 封裝 HTTP 程式（25 分鐘）

讀 app.py，先標記啟動命令、工作路徑、監聽位址、埠號、相依套件與環境變數。無須改寫應用。自行新增 Dockerfile 與 .dockerignore。選明確版本的 Python，例如 `python:3.13.12-slim-bookworm`，在 /app 安裝 requirements.txt，讓映像啟動就直接執行程式。建置內容只需兩個輸入檔，排除報告、秘密與測試。

```sh
docker build -t docker-lab1:v1 .
docker run -d --name lab1-app --memory=128m --cpus=0.5 -p 127.0.0.1:8080:8000 docker-lab1:v1
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8080/
sh tests/smoke-test.sh
```

根路徑應有 message 為 Hello Docker、非空 hostname 和正整數 pid。只有以 exec form 直接啟動 Python 且無 init 等中介時才預期 PID 1。`/live` 應是 HTTP 200 且 status 為 ok。

不重建映像，自己用 `-e APP_MESSAGE=...` 讓 lab1-a 在 8081 回傳 Hello A、lab1-b 在 8082 回傳 Hello B。保留相同的容器埠與 loopback 限制。取三者的 .Image 證明對照成立。

```sh
EXPECTED_MESSAGE='Hello A' sh tests/smoke-test.sh http://127.0.0.1:8081
EXPECTED_MESSAGE='Hello B' sh tests/smoke-test.sh http://127.0.0.1:8082
docker inspect -f '{{.Name}} {{.Image}}' lab1-app lab1-a lab1-b
```

### Task 4 · 哪一步真的重跑了（25 分鐘）

做兩個可執行版本。A 用 Dockerfile.naive，先 COPY 整個受限 context，再安裝。B 用 Dockerfile，只先複製 requirements.txt、安裝後才複製 app.py。其餘指令、base digest、輸入、builder、平台和 .dockerignore 必須一致。把輸入備份到 context 外。

```sh
docker buildx ls
time docker build --no-cache --progress=plain -f Dockerfile.naive -t docker-lab1:naive .
time docker build --no-cache --progress=plain -f Dockerfile -t docker-lab1:ordered .
docker history docker-lab1:ordered
```

接著去掉兩個 `--no-cache`，每列都先跑 A、再跑 B。

| 情境 | 唯一變動 | 各版本要記錄 |
| --- | --- | --- |
| 冷建置 | 上面的兩次，略過指令快取 | 實際執行的安裝 step、秒數 |
| 完全相同 | 不更動 | 哪些行出現 CACHED |
| 只改程式 | app.py 末尾加一行全新的註解 | 安裝是否重跑、秒數 |
| 只改相依 | 先復原 app.py，requirements.txt 新增 `colorama==0.4.6` | 安裝是否重跑、秒數 |

第四列與原基準比較。兩個檔案最後都復原。`touch` 可能只改時間戳，請改內容。不要清除全機 cache。若已有相同變體，改用未用過的註解並記下，或標記曾命中舊快取。下載速度、base 已存在及主機負載都會干擾秒數。

### Task 5 · 五個故障現場（20 分鐘）

用獨立的 lab1-fault、測試標籤與 8083，每輪只引入一項偏差。先證明正常，再記症狀。不可整份換回 Dockerfile 或清空所有容器。保留正常容器作對照。

| 注入條件 | 需要區分的兩個假設 |
| --- | --- |
| 在測試副本將 app.run 的 host 改為 127.0.0.1 並重建 | 服務未起來或只接受內部 loopback |
| 第二個容器要求已使用的 8080 | 應用故障或 Host 發布衝突 |
| 測試映像安裝後移除 Flask | 找不到模組或找不到程式 |
| 啟動參數改為不存在的路徑 | 程序已退出或只是無法連線 |
| Host 修改預設訊息，沿用舊 Image 且不掛載 | 設定覆蓋或執行版本舊 |

工具箱有 `docker ps -a`、`logs`、`inspect`、`exec`、`diff`、`history`、`stats --no-stream`。選擇能排除替代假設的最小證據。退出的程序先查 logs。修正一個條件後，用同一個請求驗證。

### Task 6 · 關掉文件再推理（15 分鐘）

關掉參考頁，用自己的話答下方概念題。畫出「檔案變動 → build → tag → 建立容器 → 啟動程序」，標出哪個動作會產生新 ID。交給同伴一個反例，請他指出你最薄弱的一步。

選做，不計時。以同一份 C 或 C++ 小程式比較包含編譯器的映像與 multi-stage 只保留執行所需檔案的映像。確認輸出相同，再比較位元組與動態函式庫。

## 實驗

用學習單的四列生命週期、三組資源觀察、三組設定和八格快取紀錄作原始資料。標出一次被推翻的預測，或指出什麼反例會推翻它。以安裝 step 的實際日誌作主要證據。把呈現給人的節錄與未整理的 log 分開。

## 概念題

1. 停止影響程序和可寫層的方式有何不同？為什麼不能在停止的容器 exec？run 與 start 各自建立什麼？
2. 同 Image 能否看到對方的新檔案？PID 都是 1 足以證明是同一程序嗎？
3. ARG、ENV、執行時 -e 分別在哪一階段生效？EXPOSE 與 -p、容器的 127.0.0.1 與 0.0.0.0 各差在哪裡？
4. 一行程式如何讓安裝失效？B 總會更快嗎？cache 命中能推斷最終映像大小嗎？未固定版本可能被什麼現象掩蓋？
5. 修改 Dockerfile、重新 build 同一個 tag、restart 舊容器，為何可能仍看到舊值？CMD、ENTRYPOINT 和 run 後面的參數如何合併或被取代？

## 驗收測試

在工作區重跑 Task 3 的三個 smoke tests。測試用獨立、無網路的 Python 容器解析 JSON，無須 Host Python。再確認兩份 Dockerfile 均能建置、四類實驗有原始證據、五個故障都有修復後的重測。

**清理**　保存觀察後，只對自己建立的名稱執行以下命令。略過未建立的名稱，另移除 lab1-fault 與自建的測試標籤。Lab 2 會提供擴充後的程式，不需要保留運行中的容器。

```sh
docker rm -f lab1 lab1-peer lab1-limited lab1-app lab1-a lab1-b
docker image rm docker-lab1:v1 docker-lab1:naive docker-lab1:ordered
```

## 交付成果

交 app.py、requirements.txt、Dockerfile、Dockerfile.naive、.dockerignore、observations.md、fault-report.md 與完整的 tests/ 目錄。附 Task 3 的三組 HTTP 結果和 .Image，保留原始預測。

## 參考資料

- Task 1 開始前讀 [Container 與 Image](https://docs.docker.com/learn/content/what-is-a-container/) 和 [docker run](https://docs.docker.com/reference/cli/docker/container/run/)。
- Task 2 查 [Resource constraints](https://docs.docker.com/engine/containers/resource_constraints/)。
- Task 3 查 [Dockerfile reference](https://docs.docker.com/reference/dockerfile/) 與 [Port publishing](https://docs.docker.com/engine/network/port-publishing/)。
- Task 4 完成預測後讀 [Optimize cache usage](https://docs.docker.com/build/cache/optimize/)。
