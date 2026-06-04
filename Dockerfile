FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# CMD запускает миграции + приложение
#CMD ["sh", "-c", "flask db upgrade && python run.py"]
CMD ["python", "run.py"]