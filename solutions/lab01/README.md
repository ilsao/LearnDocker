# Lab 1 參考實作

先寫完預測與自己的 Dockerfile，再在這個獨立目錄比對。先確認名稱與連接埠沒被占用。

```sh
docker build -t docker-lab1:v1 .
docker run -d --name lab1-app --memory=128m --cpus=0.5 -p 127.0.0.1:8080:8000 docker-lab1:v1
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS http://127.0.0.1:8080/live
sh tests/smoke-test.sh
docker rm -f lab1-app
```

`CMD` 直接以 Python 啟動，預設沒有 shell 或 init 佔據 PID 1。`EXPOSE` 記錄服務埠，`-p` 才建立 Host 對應。同映像的容器各有可寫層，停止並不刪層，移除容器才會移除該層。新容器的數字 PID 可相同，請看容器 ID 和 StartedAt。

用 GUIDE.md 的矩陣比較 Dockerfile.naive 與 Dockerfile。兩個 build context 都只放兩份輸入，改 app.py 讓前者在安裝前的 COPY 失效。後者可重用安裝步驟。這是對 cache 的預期，請附自己的實測記錄。常見診斷：無法進入已退出的容器時，先看 `docker logs` 與 State.ExitCode；同個 Host port 的衝突可由另一個容器的 Ports 欄位驗證。結束後依 GUIDE.md 清理自己建立的映像。
