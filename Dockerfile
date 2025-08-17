# Enhanced Multimodal VisAI WhatsApp Bot Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies for image processing and compilation
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    libxml2-dev \
    libxslt-dev \
    libjpeg-dev \
    libpng-dev \
    zlib1g-dev \
    curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better Docker layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Create necessary directories for multimodal functionality
RUN mkdir -p /app/generated_images \
    && mkdir -p /app/media \
    && mkdir -p /app/logs \
    && mkdir -p /app/chroma_data \
    && mkdir -p /app/knowledge_base

# Copy application code
COPY . .

# Set proper permissions for media directories
RUN chmod -R 755 /app/generated_images \
    && chmod -R 755 /app/media \
    && chmod -R 755 /app/logs \
    && chmod -R 755 /app/chroma_data

# Create non-root user for security
RUN adduser --disabled-password --gecos '' --uid 1000 appuser \
    && chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Set Python path to include the app directory
ENV PYTHONPATH=/app

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:3002/admin/health-check || exit 1

# Expose port
EXPOSE 3002

# Start the application with the correct module path
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3002", "--reload"]