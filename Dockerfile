FROM python:3.13-slim
ENV PYTHONPATH=/workspace/src PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /workspace
COPY requirements-lock.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements-lock.txt
COPY app/ app/
COPY src/ src/
COPY .streamlit/config.toml .streamlit/config.toml
EXPOSE 8501
CMD ["python","-m","streamlit","run","app/streamlit_app.py","--server.address","0.0.0.0","--server.headless","true","--browser.gatherUsageStats","false"]
