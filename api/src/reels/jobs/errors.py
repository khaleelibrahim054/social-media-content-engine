class JobPermanentError(Exception):
    """A job failed in a way another attempt cannot fix: it ends as Failed, without retries."""
