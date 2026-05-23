# Routing service — maps a category to a queue name using config routing_rules; never trusts LLM output


def resolve(category: str, routing_rules: dict[str, str]) -> str:
    route = routing_rules.get(category)
    if route is None:
        raise ValueError(f"No routing rule defined for category '{category}'")
    return route
