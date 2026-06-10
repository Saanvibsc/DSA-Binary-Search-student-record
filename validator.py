def validate_id(value):
    try:
        return int(value)
    except ValueError:
        return None


def validate_marks(value):
    try:
        marks = float(value)
    except ValueError:
        return None

    if 0 <= marks <= 100:
        return marks
    return None


def validate_required(value):
    cleaned = value.strip()
    return cleaned or None
