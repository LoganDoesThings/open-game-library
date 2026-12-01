"""Fit a core's complete frame into a resizable window and map pointer input."""


def fitted_rect(window_width, window_height, frame_width, frame_height):
    if min(window_width, window_height, frame_width, frame_height) <= 0:
        return (0, 0, 0, 0)
    scale = min(window_width / frame_width, window_height / frame_height)
    width = max(1, min(window_width, round(frame_width * scale)))
    height = max(1, min(window_height, round(frame_height * scale)))
    return ((window_width - width) // 2, (window_height - height) // 2, width, height)


def pointer_position(x, y, window_width, window_height, frame_width, frame_height):
    left, top, width, height = fitted_rect(window_width, window_height, frame_width, frame_height)
    if not width or not height:
        return (0, 0, False)
    inside = left <= x < left + width and top <= y < top + height
    px = max(-32767, min(32767, round((x - left) * 65534 / max(1, width - 1) - 32767)))
    py = max(-32767, min(32767, round((y - top) * 65534 / max(1, height - 1) - 32767)))
    return (px, py, inside)
