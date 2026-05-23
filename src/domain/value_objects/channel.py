# Channel value object — normalizes channel string to stripped lowercase
def normalize(value: str) -> str:
    return value.strip().lower()
