FROM python:3.11-slim

WORKDIR /app

#show logs immediately and avoid unnecessary Python cache files
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

#dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir -r requirements.txt

#bring in our indexing code
COPY . .

#start listening for RabbitMQ events
CMD ["python", "main.py"]
