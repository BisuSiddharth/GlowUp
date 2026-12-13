FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir -e .
COPY . .
EXPOSE 8501
CMD ["glowup", "run-all", "--offline"]
