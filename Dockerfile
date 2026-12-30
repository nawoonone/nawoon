FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PORT=10000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 10000
CMD ["sh", "-c", "python seo_patch.py; if [ -f app_final.py ]; then exec streamlit run app_final.py --server.port ${PORT:-10000} --server.address 0.0.0.0 --server.headless true; else exec streamlit run app.py --server.port ${PORT:-10000} --server.address 0.0.0.0 --server.headless true; fi"]
