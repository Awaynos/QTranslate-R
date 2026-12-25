from __future__ import annotations

# kind: network / auth / config / limit / unsupported / error
class ServiceError(Exception):
    def __init__(self, message: str, *, kind: str = "error") -> None:
        super().__init__(message)
        self.kind = kind
