FROM python:3.11-slim

# Install SQLMap and dependencies
RUN apt-get update && \
    apt-get install -y git curl && \
    git clone --depth 1 https://github.com/sqlmapproject/sqlmap.git /opt/sqlmap && \
    chmod +x /opt/sqlmap/sqlmap.py && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy wrapper script
COPY sqlmap_wrapper.py /app/
RUN chmod +x /app/sqlmap_wrapper.py

# Create workspace directory
WORKDIR /workspace

# Run as non-root user
RUN useradd -m -u 1000 scanner
USER scanner

ENTRYPOINT ["/app/sqlmap_wrapper.py"]