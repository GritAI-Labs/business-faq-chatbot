# Business FAQ Chatbot — runs on Hugging Face Spaces, Render, Railway, Fly.io, etc.
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# HF Spaces expects 7860; other hosts inject $PORT. Default 7860.
ENV PORT=7860
EXPOSE 7860
CMD ["python", "app.py"]
