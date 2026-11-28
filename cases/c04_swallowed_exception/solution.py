import json


def load_config(text):
    try:
        return json.loads(text)
    except Exception:
        pass
