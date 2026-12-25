# 環境檢查

課內預留 10 分鐘確認本機可用。安裝與首次下載請提前完成。使用可拋棄的本機 Docker 環境與假資料，避免共用正式主機。

## 工具與權限

- Linux、macOS 的 POSIX shell 或 Windows 的 WSL 2 Linux shell。Windows 請在 Linux 家目錄操作，確認 Docker 整合已開啟。
- Docker Engine 28 以上、Linux containers 與 BuildKit。參考部署的 isolated bridge 需要此版本。Docker Desktop、OrbStack 或原生 Linux 可用，平台的直連規則可能不同。
- Docker Compose 外掛需支援 `up --wait` 和 `--wait-timeout`。使用 `docker compose`。另備 curl 7.76 以上、OpenSSL、一般 shell 工具、文字編輯器和現代瀏覽器。下載 ZIP 時需要解壓縮工具。
- 建議至少給 Docker 2 顆 CPU、4 GiB 記憶體及 6 GiB 可用空間，屬教學預估。需要連線到 Docker Hub 與 PyPI。無須在 Host 安裝 Python、Nginx、PostgreSQL。

## 確認現在操作哪台主機

```sh
docker context show
docker context inspect --format '{{.Endpoints.docker.Host}}'
docker version --format '{{.Server.Version}}'
docker info --format '{{.OSType}} / {{.Architecture}}'
docker buildx version
docker compose version
docker compose up --help | grep -- --wait
curl --version
openssl version
```

確認是自己的本機 context，Server 版本至少 28、OSType 為 linux，help 中看到兩個等待選項。若 DOCKER_HOST 或 DOCKER_CONTEXT 指向遠端，先停止並切回課程用的本機環境。無法連線先啟動 Docker，避免改 socket 權限。不要把 Docker socket 掛進實驗容器。

## 預先下載與小測試

```sh
docker pull ubuntu:24.04
docker pull python:3.13.12-slim-bookworm
docker pull postgres:17.9-bookworm
docker pull nginx:1.29.6-alpine
docker pull curlimages/curl:8.18.0
docker run --rm --network none --memory=128m --cpus=0.5 ubuntu:24.04 sh -c 'echo ready; uname -r'
docker ps -a
docker network ls
docker volume ls
docker compose ls -a
```

看到 ready 與 Linux 核心版本，且執行後測試容器消失。macOS、Windows 的容器共享 Linux VM 核心。若出現 pull denied，先處理 registry 連線或配額。遇到資源限制不支援的警告請記錄並改用支援的引擎。

## 工作區與安全

每個 Lab 解壓至新目錄，打開 GUIDE.md 和 worksheet.md。不要在上一個 Lab 的目錄疊加檔案。先看工作區的程式與腳本再執行。保留一個可用的 8080，Lab 1 還會用到 8081–8083。可用 `lsof -nP -iTCP:8080 -sTCP:LISTEN` 或 Linux 的 `ss -ltn` 檢查。埠被占用就改用未使用的 Host 埠並同步測試 URL，不要終止不認識的服務。

測試用服務只發布到 127.0.0.1，使用一次性密碼。自行建立的容器須限制 CPU、記憶體，只掛載指定輸入。若需要保留舊資料，先備份再換實驗環境。切勿使用全域 prune、清空所有容器或公開完整 inspect 與 .env。完成後依各 Lab 指示清理自己建立的物件。

## 需要協助時

可查 [Docker 安裝](https://docs.docker.com/get-started/get-docker/)、[Compose 安裝](https://docs.docker.com/compose/install/) 與 [Engine 28 版本說明](https://docs.docker.com/engine/release-notes/28/)。求助手記要包含 OS、引擎版本、已遮蔽的最小命令、預期結果與第一個錯誤。
