"""Shared base for enterprise integration adapters.

Each integration exposes a `get_*` factory that returns either the real
adapter or a mock adapter depending on the USE_MOCKS setting and whether
credentials are configured.
"""
from __future__ import annotations

from abc import ABC


class Adapter(ABC):
    """Marker base class for integration adapters."""

    name: str = "adapter"
    is_mock: bool = True
