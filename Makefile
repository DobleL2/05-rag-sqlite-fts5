.PHONY: setup seed ingest eval streamlit notebooks compile clean

PYTHON := .venv/bin/python
STREAMLIT := .venv/bin/streamlit

setup:
	python3 -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

seed:
	$(PYTHON) scripts/generate_seed.py

ingest:
	$(PYTHON) -m rag_sql_demo.app.ingest

eval:
	$(PYTHON) -m rag_sql_demo.app.evals --top-k 5

streamlit:
	$(STREAMLIT) run rag_sql_demo/streamlit_app.py

notebooks:
	mkdir -p outputs/notebooks
	cd notebooks && ../$(PYTHON) -m nbconvert --execute --to notebook --output-dir ../outputs/notebooks --ExecutePreprocessor.timeout=240 *.ipynb

compile:
	$(PYTHON) -m compileall rag_sql_demo scripts

clean:
	rm -rf __pycache__ rag_sql_demo/__pycache__ rag_sql_demo/app/__pycache__ scripts/__pycache__
	rm -rf .ipynb_checkpoints notebooks/.ipynb_checkpoints outputs
	rm -f *.log *.sqlite-shm *.sqlite-wal data/*.sqlite-shm data/*.sqlite-wal
