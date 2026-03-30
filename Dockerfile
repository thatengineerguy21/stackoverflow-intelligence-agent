FROM python:3.11-slim

# Install curl for health checks and toolbox download
RUN apt-get update && apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Download the MCP Toolbox binary during build
ENV TOOLBOX_VERSION=0.23.0
RUN curl -L -o toolbox \
    https://storage.googleapis.com/genai-toolbox/v${TOOLBOX_VERSION}/linux/amd64/toolbox && \
    chmod +x toolbox

# Install Python dependencies
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy Toolbox config
COPY mcp_toolbox/tools.yaml ./tools.yaml

# Copy application code
COPY stackoverflow_agent/ ./stackoverflow_agent/
COPY static/ ./static/
COPY main.py .
COPY start.sh .
RUN chmod +x start.sh

# Cloud Run injects PORT env var (default 8080)
ENV PORT=8080
EXPOSE 8080

CMD ["./start.sh"]
