FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py index.html ./

# Alamat service API dikirim saat container dijalankan (API_URL), tidak ditulis di image
ENV PORT=80
EXPOSE 80

CMD ["python", "app.py"]
