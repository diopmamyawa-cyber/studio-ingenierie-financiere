FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils texlive-latex-base texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended texlive-lang-french texlive-science lmodern && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8501

RUN python -c "import os, streamlit; p = os.path.join(os.path.dirname(streamlit.__file__), 'static', 'index.html'); s = open(p, encoding='utf-8').read().replace('<title>Streamlit</title>', '<title>MatrixPlan Express — Studio d’Ingénierie Financière</title>'); open(p, 'w', encoding='utf-8').write(s)"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
