"""Which failures say something about the record itself, and which only that a service is away."""

from sqlalchemy.exc import DataError, IntegrityError

from masir_api.core_client import CoreError

# 401 is Masir's own sign-in; the other three ask to come back later
COME_BACK = {401, 408, 425, 429}
KAFKA = {"MessageSizeTooLargeError", "InvalidTopicError"}


def lasting(exc: Exception) -> bool:
    """Trying this record again cannot help until somebody changes something."""
    if isinstance(exc, CoreError):
        return 400 <= exc.status < 500 and exc.status not in COME_BACK
    broken = (AttributeError, DataError, IntegrityError, LookupError, TypeError, ValueError)
    return isinstance(exc, broken) or type(exc).__name__ in KAFKA
