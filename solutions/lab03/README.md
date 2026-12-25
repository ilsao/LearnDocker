# Lab 3 參考部署與還原手冊

在獨立工作區執行，限本機教學假資料。先完成自己的設計再對照。本範例採 Docker Engine 28 以上 Linux containers、Compose 外掛、POSIX shell、curl、OpenSSL 及 8080。新終端機要重新設定相同 project 名稱。若名稱或埠已被占用，改用新的 project，並 `export LAB_PORT=18080`。先用 `docker compose ls -a` 和 `docker volume ls` 檢查。

## 首次啟動

```sh
export COMPOSE_PROJECT_NAME=ldcap
mkdir -m 700 secrets &&
  (umask 077; set -C; openssl rand -hex 32 > secrets/db_password) &&
  chmod 444 secrets/db_password &&
  docker compose up -d --build --wait &&
  sh tests/acceptance.sh
```

只有第一次建立秘密。父目錄 700 限制主機其他一般使用者穿越。檔案 444 使容器內非 root 的應用與 DB 能讀取唯讀掛載。請確保檔案留在受保護目錄，Linux bind mount 的權限取決於主機檔案。這不是加密。既有卷要沿用原密碼，改檔不會變更 DB 角色密碼。遺失時先用可信備份復原，禁止直接刪卷。此單機教材的應用沿用初始化角色，權限高，未設身分驗證、TLS 或外部秘密管理，不適合公網。

開啟 http://127.0.0.1:8080/ ，儲存鍵 first，改值再讀。僅 gateway 發布埠。`docker compose ps` 應顯示三個 healthy。`sh tests/acceptance.sh` 額外檢查兩個網路的實際成員、跨網路直連、secret 檔授權與 HTTP。它會寫一筆測試筆記。此命令不代表已驗完備份、映像歷史與交接。

## 開發與部署

```sh
docker compose -f compose.yaml -f compose.dev.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.dev.yaml logs --tail=30 api
docker compose -f compose.yaml -f compose.deploy.yaml up -d --build --wait
```

兩種模式共用同一 project，依序切換，勿同時操作。開發以唯讀來源掛載與 Gunicorn reload 與 debug 日誌 觀察 Host 的修改。部署以 Gunicorn 啟動，HTML 和程式放進各自的映像，設定檔保持唯讀。切換後用對應的 -f 組合執行管理命令。以下先回到基本模式，`docker compose up -d --build --wait`。

## 故障重現

先寫入獨有內容，檢查 ID 和 RestartCount，記下時間。`docker compose stop db` 後應見 /api/live 仍 200、/api/ready 與讀取 503。`docker compose start db` 後以同一個 key 重讀並比較 API ID。另測 `docker compose stop api`，預期根頁仍 200、/api/live 502。`docker compose up -d --no-deps --force-recreate --wait api` 後重試。Nginx 透過 Docker DNS 重新解析，舊位址可能快取約兩秒。逾時時用 `docker compose logs --tail=40 api db gateway` 與 `docker compose ps -a` 比對，不要貼出秘密。驗證持久化採 `docker compose down` 和再次啟動，保留卷。

## 獨立備份與還原

先用前端建立至少五筆不同內容，包含中文。暫停寫入，確保 ldrestore-check 是未用過的名字。只還原自己信任的本機 archive，因為還原會執行 SQL。用受保護的新目錄保存 dump 和比對資料。

```sh
mkdir -m 700 backups
sh scripts/backup.sh backups/notes.dump
sh scripts/restore.sh backups/notes.dump ldrestore-check
query='SELECT json_agg(notes ORDER BY key) FROM notes'
docker compose exec -T db psql -U notes -d notes -Atv ON_ERROR_STOP=1 -c "$query" > backups/source.json
docker compose -p ldrestore-check exec -T db psql -U notes -d notes -Atv ON_ERROR_STOP=1 -c "$query" > backups/restored.json
cmp backups/source.json backups/restored.json
```

逐條確認命令成功、兩份檔案非空、至少五列且 cmp 結束碼為 0。還原在新 project 只啟動 db，用單一 transaction 還原以取代新卷的初始化表，拒絕使用舊 project 或已存在的備份路徑。失敗時保留獨立環境供查明，不要改在原 DB 嘗試。確認兩個 Mounts 的卷名不同。比對成功且取得保留許可後，只移除本次還原副本 `docker compose -p ldrestore-check down -v`。原專案以 `docker compose down` 停止並保留卷、secret 與備份。
