# Python 3.13のslim imageを使用
FROM python:3.13-slim

# 作業ディレクトリを設定
WORKDIR /app

# システムパッケージの更新とCleanup
RUN apt update && apt install -y \
    --no-install-recommends \
    gcc \
    libffi-dev \
    libnacl-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Pythonの出力をバッファリングしない設定
ENV PYTHONUNBUFFERED=1

# requirements.txtをコピーして依存関係をインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションの必要なファイルとディレクトリをコピー
COPY bot.py .
COPY cogs/ ./cogs/
COPY scraper/ ./scraper/
COPY data/ ./data/

# 実行するコマンドを指定
CMD ["python", "bot.py"]