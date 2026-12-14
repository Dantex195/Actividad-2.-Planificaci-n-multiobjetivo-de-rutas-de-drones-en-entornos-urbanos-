PYTHON := python3

.PHONY: run test clean

run:
	$(PYTHON) instancia.py
	$(PYTHON) analisi.py

test:
	$(PYTHON) -m unittest discover -s prueba -p "test*.py" -v

clean:
	rm -rf __pycache__ */__pycache__ instancias/*.json resultados/*.json resultados/*.png
