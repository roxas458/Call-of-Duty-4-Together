"""Abstract 2D shared canvas state; independent of any game."""
from dataclasses import dataclass
import math

WIDTH, HEIGHT = 640, 360
MAX_STEP = 16

@dataclass
class Marker:
    x: float = WIDTH / 2
    y: float = HEIGHT / 2
    heading: float = 0.0
    seq: int = 0

    def apply(self, message):
        seq = message.get("seq")
        dx, dy = message.get("dx"), message.get("dy")
        if type(seq) is not int or not self.seq < seq <= 2**31 - 1:
            return False
        if type(dx) not in (int, float) or type(dy) not in (int, float):
            return False
        if not (-1 <= dx <= 1 and -1 <= dy <= 1):
            return False
        length = math.hypot(dx, dy)
        if length == 0:
            return False
        scale = MAX_STEP / max(1, length)
        self.x = min(WIDTH - 12, max(12, self.x + dx * scale))
        self.y = min(HEIGHT - 12, max(12, self.y + dy * scale))
        self.heading = math.degrees(math.atan2(dy, dx)) % 360
        self.seq = seq
        return True

    def snapshot(self, ident, name):
        return {"id": ident, "name": name, "x": round(self.x, 3),
                "y": round(self.y, 3), "heading": round(self.heading, 3), "seq": self.seq}


def interpolate(current, target, alpha):
    alpha = min(1.0, max(0.0, alpha))
    return current + (target - current) * alpha


def interpolate_angle(current, target, alpha):
    delta = (target - current + 180) % 360 - 180
    return (interpolate(current, current + delta, alpha)) % 360
