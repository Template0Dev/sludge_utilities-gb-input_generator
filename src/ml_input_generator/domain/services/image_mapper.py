"""
Image mapping domain service.
Domain layer.
"""


def get_image_filename_pattern(prefix: str, start: int, end: int) -> str:
    """
    Generate the search pattern for the image based on prefix and interval.
    Example: Prefix 'Шлам', start 3165, end 3170 -> "Шлам [3165-3170].*"
    """
    return f"{prefix} [{start}-{end}].*"
