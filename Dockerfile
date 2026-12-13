FROM python:3.13-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only what runs, so secrets and local CSV files never enter the image.
COPY app ./app
COPY ui ./ui
COPY .streamlit/config.toml ./.streamlit/config.toml
COPY sample_data/store_sales.csv ./sample_data/store_sales.csv

RUN useradd --create-home appuser && mkdir data logs && chown appuser data logs
USER appuser

EXPOSE 8501
# The API listens only inside the container; Streamlit is the public door.
CMD ["sh", "-c", "uvicorn app.main:app --host 127.0.0.1 --port 8000 & exec streamlit run ui/streamlit_app.py --server.address 0.0.0.0 --server.port ${PORT:-8501} --server.headless true --server.maxUploadSize ${MAX_UPLOAD_MB:-20}"]
