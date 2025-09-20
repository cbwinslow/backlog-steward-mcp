FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install -e .
EXPOSE 8080 8081
ENTRYPOINT ["steward"]
CMD ["web", "--host", "0.0.0.0", "--port", "8081"]
