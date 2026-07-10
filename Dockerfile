FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN addgroup --system scanner && adduser --system --ingroup scanner scanner

COPY requirements.txt requirements.lock.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.lock.txt

COPY . .

USER scanner

CMD ["python", "-m", "app.main"]
