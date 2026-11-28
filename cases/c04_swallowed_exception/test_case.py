from solution import load_config
assert load_config('{"a": 1}') == {"a": 1}
try:
    load_config("{bad")
except ValueError:
    pass
else:
    raise AssertionError("expected ValueError")
