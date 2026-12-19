"""Flighty 4.12 capability negotiation for the contracts this client supports."""

from __future__ import annotations

import base64
from functools import lru_cache
from typing import Any

from . import proto


def client_capabilities(*, include_connectivity: bool = False) -> dict[str, Any]:
    """Return a fresh payload for both HTTP negotiation and device updates."""
    # Build 4919 defines FLIGHT_CONNECTIVITY (4) but omits it from the default list.
    features = ["NON_ACTUAL_GATES", "FLIGHT_CONTENT_IDS_ON_SYNC", "WHEN_TO_LEAVE"]
    if include_connectivity:
        features.append("FLIGHT_CONNECTIVITY")
    return {
        "generations": {"AIRPORT": 1, "WHEN_TO_LEAVE_PLAN": 1},
        "features": features,
    }


@lru_cache(maxsize=2)
def capability_header(*, include_connectivity: bool = False) -> str:
    """Match the app: binary protobuf, base64url alphabet, no padding."""
    capabilities = client_capabilities(include_connectivity=include_connectivity)
    wire = proto.encode("ClientCapabilitiesProto", capabilities)
    return base64.urlsafe_b64encode(wire).decode("ascii").rstrip("=")
