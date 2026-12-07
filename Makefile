.PHONY: install generate ingest transform pipeline test app clean

PY ?= python

install:
	$(PY) -m pip install -r requirements-dev.txt

generate:
	$(PY) -m pesoguard.synth.generate --out data/raw

ingest:
	$(PY) -c "from pesoguard.pipeline.ingest import load_raw; print(load_raw('data/raw', 'data/warehouse.duckdb'))"

transform:
	cd dbt && dbt build --profiles-dir .

pipeline:
	$(PY) -m pesoguard.pipeline.flow

test:
	$(PY) -m pytest -q

app:
	streamlit run app/streamlit_app.py

clean:
	rm -rf data/raw data/warehouse.duckdb dbt/target dbt/logs
