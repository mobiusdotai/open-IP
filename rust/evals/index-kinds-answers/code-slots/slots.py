from datetime import datetime, timedelta


def free_slots(busy, day_start, day_end, minutes, step=15, buffer=0):
    if minutes <= 0 or step <= 0 or buffer < 0 or day_end <= day_start:
        raise ValueError("bad argument")
    blocks = []
    for a, b in busy:
        if b < a:
            raise ValueError("bad interval")
        if a == b:
            continue
        blocks.append((a - timedelta(minutes=buffer), b + timedelta(minutes=buffer)))
    out, t = [], day_start
    while t + timedelta(minutes=minutes) <= day_end:
        e = t + timedelta(minutes=minutes)
        if all(e <= a or t >= b for a, b in blocks):
            out.append((t, e))
        t += timedelta(minutes=step)
    return out
