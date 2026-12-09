import secrets
import uuid as _uuid
from typing import Optional


class ManodaAuth:
    """Client identity and session state for manoda.co API requests.

    Mirrors the MovieBoxAuth pattern: guest-mode identity with gaid/uuid
    that can be refreshed or replaced with an authenticated session.
    """

    def __init__(self, gaid: Optional[str] = None, uuid: Optional[str] = None):
        self.gaid = gaid or str(_uuid.uuid4())
        self.uuid = uuid or str(_uuid.uuid4())
        self.is_guest_mode = True
        self.token: Optional[str] = None
        self.user_id: Optional[str] = None

    def update_session(self, token: str, user_id: Optional[str] = None) -> None:
        """Upgrade from guest mode to an authenticated session."""
        self.token = token
        self.user_id = user_id or str(_uuid.uuid4())
        self.is_guest_mode = False

    def login_guest(self) -> None:
        """Reset back to anonymous guest identity."""
        self.gaid = str(_uuid.uuid4())
        self.uuid = str(_uuid.uuid4())
        self.token = None
        self.user_id = None
        self.is_guest_mode = True

    def issue_bearer_token(self, user_id: str) -> tuple[str, str]:
        """Issue a demo session ID and bearer token."""
        return secrets.token_urlsafe(16), f"demo.{user_id}.{secrets.token_hex(12)}"
