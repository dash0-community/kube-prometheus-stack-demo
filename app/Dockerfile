FROM python:3.13.17-slim
RUN pip install --no-cache-dir prometheus-client==0.26.0
WORKDIR /app
COPY checkout.py alert_sink.py ./
USER 65534
ENTRYPOINT ["python", "-u"]
CMD ["checkout.py"]
