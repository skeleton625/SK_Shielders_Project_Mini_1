FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash coreutils findutils grep iproute2 php-cli procps sed \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir docker==7.1.0

WORKDIR /opt/lab
RUN install -d -m 0755 /workspace
COPY server.py run_job.py ./

ENV SANDBOX_IMAGE=shielder-lesson-executor:local
EXPOSE 8081

CMD ["python", "/opt/lab/server.py"]
