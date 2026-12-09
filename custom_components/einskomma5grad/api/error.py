class ApiError(Exception):
    """Base class for all API related errors"""



class AuthenticationError(ApiError):
    """Raised when there is an authentication error"""

    def __init__(self, message="Authentication failed"):
        self.message = message
        super().__init__(self.message)


class InvalidCredentialsError(AuthenticationError):
    """Raised when the stored sign-in is no longer valid and the user has to sign in again.

    That is the case when there is no token at all (e.g. after the migration from the
    password login) or when Auth0 rejects the refresh token (`invalid_grant`).
    """

    def __init__(self, message="Invalid credentials"):
        super().__init__(message)


class InvalidCallbackError(AuthenticationError):
    """Raised when the pasted callback URL contains no authorization code."""

    def __init__(self, message="No authorization code found"):
        super().__init__(message)


class AuthorizationFailedError(AuthenticationError):
    """Raised when Auth0 reports an error in the callback URL instead of a code."""

    def __init__(self, error: str, description: str | None = None, state: str | None = None):
        self.error = error
        self.description = description
        # State of the login the error belongs to, to tell an old login from the current one.
        self.state = state
        super().__init__(f"Authorization failed: {error}" + (f" ({description})" if description else ""))


class CodeExpiredError(AuthenticationError):
    """Raised when Auth0 rejects an authorization code: expired, already used or from another login."""

    def __init__(self, message="Authorization code expired or invalid"):
        super().__init__(message)


class RequestError(ApiError):
    """Raised when there is an error making a request"""

    def __init__(self, message="Request failed"):
        self.message = message
        super().__init__(self.message)
