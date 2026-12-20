FROM python:3.12-slim
WORKDIR /app
COPY app.py rescue.py /app/
COPY static/ /app/static/
USER 65532:65532
ENV PORT=8080 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8080
CMD ["python", "app.py", "--host", "0.0.0.0", "--public-demo"]
