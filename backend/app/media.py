from hashlib import sha256
from pathlib import Path


class AvatarStorage:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, chat_key: str, content: bytes) -> str:
        filename = f"{sha256(chat_key.encode('utf-8')).hexdigest()}.jpg"
        (self.root / filename).write_bytes(content)
        return filename

    @staticmethod
    def url(filename: str) -> str:
        return f"/media/chat-avatars/{filename}"
