# 最後二十分鐘的遷移題

請在完成三個 Lab 後才閱讀。你接手一個團隊狀態看板。使用下方完整程式作為新目錄的 board.py，不改應用邏輯。自行決定如何封裝及啟動，限制資源，只允許本機連線，不能沿用 Notes 的容器與資料。

## 程式

```python
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

record = Path(os.getenv("BOARD_DIR", "/state")) / "status.txt"


class Board(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/live":
            body = b"online"
        elif self.path == "/status":
            try:
                body = record.read_bytes()
            except FileNotFoundError:
                self.send_error(404)
                return
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/status":
            self.send_error(404)
            return
        try:
            record.write_text("checked in")
        except OSError:
            self.send_error(503)
            return
        self.send_response(204)
        self.end_headers()


HTTPServer(("0.0.0.0", int(os.getenv("BOARD_PORT", "7070"))), Board).serve_forever()
```

## 驗收

先說出你的預測，再驗證 /live 回 200、第一次 GET /status 回 404、POST /status 回 204，替換容器後 GET /status 仍回 checked in。若遇到故障，保留第一個錯誤、能排除另一假設的證據和最小修復。說明為何某個 200 無法證明完整可用。最後只清理本題建立的資源。
