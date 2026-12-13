TARGETS := hosted-smoke activate-db parity doctor setup up down status logs migrate download data-check preprocess notebook train evaluate explain export-model test test-api test-ml test-e2e access demo lint format build report smoke
.PHONY: $(TARGETS)
$(TARGETS):
	./fg $@
