FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Create data directory
RUN mkdir -p data

# Expose port for API
EXPOSE 8000

# Run pipeline first, then start API
CMD ["sh", "-c", "python pipeline.py && uvicorn api:app --host 0.0.0.0 --port 8000"]