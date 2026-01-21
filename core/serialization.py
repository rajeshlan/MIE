def normalize_enum(value):
    if value is None:
        return None
    return str(value).split(".")[-1]
