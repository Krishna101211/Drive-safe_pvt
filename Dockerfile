# ---------- 1) build the website (React + Vite) ----------
FROM node:22-alpine AS web
WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html tsconfig.json vite.config.ts ./
COPY public ./public
COPY src ./src
RUN npm run build

# ---------- 2) run the API + website (FastAPI) ----------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STATIC_DIR=/app/static \
    DATA_DIR=/app/data \
    PORT=3000
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
# understanding by meaning: multilingual-e5-small (MIT, 8-bit ONNX copy by Xenova). Pinned revisions + checksums:
# a changed file fails the build. Downloaded before the app code is copied, so a code change does not download again.
ARG E5_ONNX=https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/onnx/model_quantized.onnx
ARG E5_SPM=https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/sentencepiece.bpe.model
RUN mkdir -p models/e5-small \
 && python -c "import urllib.request as u, sys; u.urlretrieve(sys.argv[1], sys.argv[2])" "$E5_ONNX" models/e5-small/model.onnx \
 && python -c "import urllib.request as u, sys; u.urlretrieve(sys.argv[1], sys.argv[2])" "$E5_SPM" models/e5-small/sentencepiece.bpe.model \
 && echo "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193  models/e5-small/model.onnx" | sha256sum -c - \
 && echo "cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865  models/e5-small/sentencepiece.bpe.model" | sha256sum -c -
COPY backend/app ./app
# optimise the model once and encode the example sentences once, HERE: the small server only loads them
RUN python -m app.nlu.semantic build && rm models/e5-small/model.onnx
COPY --from=web /web/dist ./static
RUN useradd --create-home --uid 10001 drivesafe && mkdir -p /app/data && chown drivesafe /app/data
USER drivesafe
EXPOSE 3000
# --proxy-headers: real visitor IP behind a hosting proxy (used by the per-visitor rate limit)
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
