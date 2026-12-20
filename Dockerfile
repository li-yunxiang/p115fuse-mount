FROM python:3.13-slim

RUN sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends fuse3 \
    && rm -rf /var/lib/apt/lists/* \
    && echo "user_allow_other" >> /etc/fuse.conf \
    && pip install --no-cache-dir -U -i https://pypi.tuna.tsinghua.edu.cn/simple p115fuse

COPY mount_subdir.py /app/mount_subdir.py

ENTRYPOINT ["python3", "/app/mount_subdir.py"]
