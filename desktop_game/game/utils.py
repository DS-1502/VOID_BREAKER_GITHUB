def clamp(value, low, high):
    return max(low, min(high, value))

def norm_uid(uid):
    return " ".join(str(uid).upper().split())
