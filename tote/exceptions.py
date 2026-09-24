from typing import Optional


class ToteAPIError(Exception):
    """Raised when the API returns a non-2xx status or GraphQL `errors`."""

    def __init__(self, message: str, errors: Optional[list] = None, response=None):
        super().__init__(message)
        self.errors = errors or []
        self.response = response
