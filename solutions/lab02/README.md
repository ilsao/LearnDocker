# Lab 2 參考部署

手動部署會建立 .ld-owner- 開頭的本機識別檔。請留在原工作區，勿複製或提交。重建與清理會核對其內容和 Docker 物件標籤。

本目錄是獨立對照，請先嘗試自己的 CLI 方案。使用本機測試資料，確保 8080、ldmanual 前綴與 Compose project 名稱可用。設定只接受十六進位的一次性密碼。請在同一終端機操作，不要輸出 .env。

```sh
(umask 077; set -C; printf 'DB_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env)
export COMPOSE_PROJECT_NAME=ldnotes
sh scripts/manual.sh up
curl --retry 15 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8080/ready
sh tests/smoke-test.sh
sh scripts/manual.sh recreate
curl --retry 15 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8080/ready
```

把 smoke 輸出的 key 帶入 GET /notes/該代號，確認值仍為「Docker 更新」。先保存證據，`sh scripts/manual.sh down` 會只移除這組帶標籤的手動資源，**包括手動卷**。再用全新 Compose 卷驗證宣告式設定。

```sh
docker compose config -q
docker compose up -d --build --wait
sh tests/smoke-test.sh
docker compose down
sh tests/measure.sh started > started.csv
sh tests/measure.sh healthy > healthy.csv
```

要換埠可在兩種操作前 `export LAB_PORT=18080`，smoke-test.sh 加上對應 URL。延遲器只覆寫 DB 入口與依賴條件。日常 up 沒有延遲，DB 的健康檢查透過 TCP 查詢必要欄位，避免把 init 中的本機 socket 當成可對外服務。實際觀察以兩份 CSV 為準。

同一 bridge 內用服務名稱，不發布 5432。重建後若資料消失先查 Mounts 與 project，若只有第二次改密碼失敗則查初次初始化時的卷。Lab 2 使用拋棄式密碼環境變數，inspect 可能顯示它，禁止提交。結束先確認備份與 project 歸屬，確定無須保留此實驗資料才執行 `docker compose down -v --rmi local`。
