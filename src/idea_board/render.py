from __future__ import annotations

import re

_TEMPLATE_VAR_RE = re.compile(r"{{\s*([a-zA-Z0-9_]+)\s*}}")


def render_template(template: str, variables: dict[str, str]) -> str:
    missing: set[str] = set()

    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            missing.add(key)
            return match.group(0)
        return variables[key]

    rendered = _TEMPLATE_VAR_RE.sub(replace, template)
    if missing:
        missing_keys = ", ".join(sorted(missing))
        raise ValueError(f"Missing template variables: {missing_keys}")
    return rendered
