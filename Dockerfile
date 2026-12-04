# SmartPortier: ten sam kod co na GitHub Actions, gotowy do uruchomienia na własnym serwerze.
# Dane (Parquet, ustawienia klientów, surowe eksporty) są w woluminie /data, nie w obrazie.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORTIER_DATA=/data PYTHONUNBUFFERED=1
VOLUME ["/data"]
ENTRYPOINT ["python", "-m", "portier"]
CMD ["stats"]
