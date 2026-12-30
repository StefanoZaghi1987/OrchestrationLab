"""One home for the limits of an annotation of GitHub Actions, and for its escaping.

The annotations of a job can be read without a login; the logs of the job cannot.
"""
MOST = 10  # GitHub keeps ten annotations of one kind for each step.
LONGEST = 4000  # GitHub cuts an annotation at 4096 characters.


def escaped(text):
    """Put the text on one line of an annotation: a percent grows to %25, a line end becomes %0A."""
    return text.replace("%", "%25").replace("\n", "%0A")


def joined(lines):
    """Join the lines of one annotation, after escaped(): a line end between them becomes %0A."""
    return "%0A".join(lines)
