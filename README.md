# LearnDocker

用同一套 Notes 應用學 Docker 與 Docker Compose。第一個 Lab 追蹤容器與映像，第二個先手動部署再改用 Compose，最後交接一個能從故障中復原的系統。全程不必寫應用邏輯。

## 從這裡開始

先看[課綱](syllabus.md)與[環境檢查](prerequisites.md)。安裝和下載另計，課內目標 8 小時。準備本機 Docker、Compose、POSIX shell、curl、OpenSSL 和瀏覽器即可。每次實驗先記預測，再跑指令。

| 教材 | 時間 | 需要證明的事 |
| --- | --- | --- |
| [Lab 1 · Container Fundamentals](labs/lab01-container-fundamentals/README.md) | 120 分 | 同一映像如何產生不同結果 |
| [Lab 2 · Multi-Container Architecture](labs/lab02-multi-container/README.md) | 150 分 | 名稱、儲存和服務就緒能否分開驗證 |
| [Lab 3 · Reliable Application Deployment](labs/lab03-reliable-deployment/README.md) | 180 分 | 別人能否部署、診斷和還原你的系統 |

在 repository 根目錄選一個編號產生工作區。下列範例只準備第一個 Lab。用 2、3 和各自的新路徑準備後兩個。網站下載包提供相同檔案。

```sh
sh scripts/prepare.sh 1 work/lab1
cd work/lab1
```

從 GUIDE.md 開始，填 worksheet.md。直接在倉庫的 starter/ 內操作會缺少共用檔案。工作區預設從 Git 排除，繳交前將要求的檔案另存到自己的 repository，檢查敏感資料。

## 教師教材與參考解答

[教師指南](instructor/teaching-guide.md) · [評分規準](instructor/grading-rubric.md) · [常見錯誤](instructor/common-mistakes.md)

學生網站保留[遷移題](transfer.md)，不發布教師教材與解答。公開倉庫仍可直接查閱這些檔案。授課時可只發網站或當次的起始包。

| 參考解答 | 在倉庫根目錄產生完整對照工作區 |
| --- | --- |
| [Lab 1 容器基礎](solutions/lab01/README.md) | `sh scripts/prepare.sh 1 work/review1 --solution` |
| [Lab 2 多容器架構](solutions/lab02/README.md) | `sh scripts/prepare.sh 2 work/review2 --solution` |
| [Lab 3 可靠部署](solutions/lab03/README.md) | `sh scripts/prepare.sh 3 work/review3 --solution` |

每次選用新目錄，再依該目錄的 README.md 操作。solutions/ 僅保存差異，勿直接在那裡執行 Compose。

## 網站與維護

網站原始碼在 website/。只需要閱讀教材時，不必安裝以下工具。維護者使用 uv、Python 3.13 或 3.14、Make。

```sh
uv sync --locked
make build
make serve
```

開啟 http://127.0.0.1:4173/ 。輸出目錄 dist/ 可放在靜態主機的子路徑。變更教材後重建。詳細檢查入口見 [AGENTS.md](AGENTS.md)。

## GitHub Pages

[部署流程](.github/workflows/course.yml)在 PR 執行驗證。直接推送到 `main` 或合併 PR 至 `main` 會觸發同一個 push 流程。提交檢查、網站建置、瀏覽器與 Docker 測試全部通過後，才會上傳 `dist/` 並部署到 `github-pages` 環境。部署網址見成功的 Actions 執行摘要。

本專案的發布網址為 [LearnDocker](https://ilsao.github.io/LearnDocker/)，首次部署成功後即可瀏覽。新倉庫需在 Settings → Pages → Build and deployment 將 Source 設為 [GitHub Actions](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。請勿將含教師教材和解答的倉庫根目錄直接發布。

## 維護者檢查

```sh
make hooks
make check
PLAYWRIGHT_SKIP_BROWSER_GC=1 uv run --locked playwright install chromium --only-shell
make browser
make integration
```

`make hooks` 只設定目前 clone 的 core.hooksPath。已有自訂 hook 路徑時會停止。`make check` 不需要 Docker。`make integration` 需本機 Unix socket 的 Docker Engine 28+ 和 Chromium，會建立有隨機前綴的臨時測試物件，測試後回收。建置需要網路，請在沒有正式工作負載的本機環境執行。測試不會清除其他專案或全域快取。若要預覽其他埠可用 `make serve PORT=4174`。

`python3 scripts/policy.py range BASE HEAD` 檢查提交範圍的主旨、空白與決策紀錄。以實際 Git 基準版本替換 BASE。CI 在推送到 main 或更新 PR 時重跑。規則能拒絕已知敏感路徑和 .env.example 的非空密碼，仍需人工查看其他內容是否包含敏感資訊。
