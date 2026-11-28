"""ak — anime ink kit: code-drawn TV-anime frames (cel ink, tone, light, impact FX, film finish).
Original implementation. Canvas size is set per film with ak.size(w, h)."""
W, H = 1080, 1920


def size(w, h):
    global W, H
    W, H = int(w), int(h)
