MIN_MESSAGE_LENGTH = 10


def passes_length_filter(text: str) -> bool:
    return len(text.strip()) >= MIN_MESSAGE_LENGTH
