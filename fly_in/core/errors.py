"""Base class of the errors that Fly-in reports to the user."""


class FlyInError(Exception):
    """Base of every error the program raises on purpose.

    The command line catches this class, prints the message and exits
    with an error code, so the user never sees a Python traceback.
    """
