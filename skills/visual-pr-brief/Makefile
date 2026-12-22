# visual-pr-brief: JSON spec in, SVG + PNG out, rendered in a throwaway container.

IMAGE := visual-pr-brief

.PHONY: build render

build:
	@docker build -q -t $(IMAGE) . >/dev/null

# Usage: make render SPEC=path/to/brief.json
# Writes brief.svg and brief.png next to the spec. Builds first every time: a no-op
# when cached, and it means an edited render.py can never run stale.
# $$PWD would be this directory under `make -C`, so relative paths use CALLER.
render: export CALLER := $(PWD)
render: export SPEC := $(SPEC)
render: build
	@case "$$SPEC" in "") echo 'usage: make render SPEC=path/to/brief.json' >&2; exit 1;; /*) ;; *) SPEC="$$CALLER/$$SPEC";; esac; \
	test -f "$$SPEC" || { echo "no such spec: $$SPEC" >&2; exit 1; }; \
	dir=$$(dirname "$$SPEC"); name=$$(basename "$$SPEC" .json); \
	docker run --rm -i \
		--network none --read-only --tmpfs /tmp \
		--cap-drop ALL --security-opt no-new-privileges \
		--memory 512m --pids-limit 64 \
		--user "$$(id -u):$$(id -g)" \
		--mount "type=bind,src=$$dir,dst=/out" \
		$(IMAGE) "/out/$$name" < "$$SPEC" \
	&& echo "$$dir/$$name.svg" && echo "$$dir/$$name.png"
