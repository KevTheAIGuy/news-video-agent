from .base import Publisher  # noqa: F401
from .blotato import BlotatoPublisher  # noqa: F401


def get_publisher(name: str) -> Publisher:
    if name == "blotato":
        return BlotatoPublisher()
    raise ValueError(f"Unknown publisher: {name}")
