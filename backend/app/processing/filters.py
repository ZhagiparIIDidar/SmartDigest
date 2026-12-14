MIN_MESSAGE_LENGTH = 10
NOISE_PHRASES = ("привет", "как дела")


def passes_length_filter(text: str) -> bool:
    return len(text.strip()) >= MIN_MESSAGE_LENGTH


def passes_content_filter(text: str) -> bool:
    normalized = " ".join(text.lower().split()).strip("!?.,:;-")
    return normalized not in NOISE_PHRASES
