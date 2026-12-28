FROM python:3.13-slim
WORKDIR /FU
COPY src/requirements.txt src/
RUN pip install --no-cache-dir -r src/requirements.txt
COPY assets assets/
COPY src src/
CMD ["python", "src/main.py"]
