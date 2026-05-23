.PHONY: run validate clean install

install:
	pip install -r requirements.txt

run:
	python run.py

validate:
	python validate.py

clean:
	rm -f normalized_tickets.json triage_predictions.json review_overrides.json \
	      final_queue.json queue_summary.md escalations.json llm_calls.jsonl
