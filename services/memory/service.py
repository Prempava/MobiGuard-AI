"""Road and personal memory on Hindsight. No silent fallback."""
import logging
import os

log = logging.getLogger(__name__)
ROAD_BANK = "mobiguard-road"


class MemoryUnavailable(RuntimeError):
    pass


def hindsight_from_env():
    from hindsight_client import Hindsight
    return Hindsight(base_url=os.environ["HINDSIGHT_API_URL"], api_key=os.getenv("HINDSIGHT_API_KEY") or None)


def _call(fn, **kwargs):
    try:
        return fn(**kwargs)
    except Exception as exc:
        log.exception("Hindsight call failed")
        raise MemoryUnavailable("memory service unavailable") from exc


class RoadMemory:
    def __init__(self, client):
        self.client = client

    def retain(self, incident):
        if incident.status not in {"verified", "resolved"}:
            raise ValueError("only verified or resolved incidents are remembered")
        # Reporter identities are deliberately left out. document_id replaces older versions.
        _call(self.client.retain, bank_id=ROAD_BANK, document_id=incident.id,
              content=f"{incident.kind} at {incident.lat},{incident.lon}. Status: {incident.status}. {incident.description}",
              tags=[f"incident:{incident.id}"])

    def recall(self, incident_ids):
        if not incident_ids:  # an empty tag filter must never search everything
            return []
        response = _call(self.client.recall, bank_id=ROAD_BANK, query="road hazards and their status",
                         tags=[f"incident:{i}" for i in incident_ids], tags_match="any_strict")
        return [r.text for r in response.results]


class PersonalMemory:
    """One bank per user. user_id must come from the auth token, never the request body."""

    def __init__(self, client, user_id: str):
        if not user_id:
            raise PermissionError("authenticated user required")
        self.client, self.bank = client, f"mobiguard-user-{user_id}"

    def retain(self, preference: str, consent: bool):
        if not consent:
            raise PermissionError("consent required")
        _call(self.client.retain, bank_id=self.bank, content=preference)

    def recall(self, query: str):
        return [r.text for r in _call(self.client.recall, bank_id=self.bank, query=query).results]
