# use python for the ingestion service
FROM python:3.12-slim

# folder where the code will run
WORKDIR /app

# install the libraries we need
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# copy the ingestion code
COPY *.py .

# port used by the API
EXPOSE 8000

# start the ingestion API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]