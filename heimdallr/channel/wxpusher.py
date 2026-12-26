import re
from typing import Tuple

import requests

from heimdallr.channel.base import Channel, Message
from heimdallr.config.config import get_config_str
from heimdallr.config.definition import SUFFIX_WXPUSHER_SPT
from heimdallr.exception import ParamException

ENDPOINT = "https://wxpusher.zjiecode.com/api/send/message/simple-push"


class WxPusherMessage(Message):
    def __init__(self, title: str, body: str, **kwargs) -> None:
        super().__init__(title, body)

    def render_message(self) -> str:
        return "\n".join(part for part in (self.title, self.body) if part and part.strip())


def _accepted(result: object) -> bool:
    return isinstance(result, dict) and result.get("code") == 1000 and result.get("success", True) is True


class WxPusher(Channel):
    def __init__(self, name: str, type: str) -> None:
        super().__init__(name, type)
        self._build_channel()

    def _build_channel(self) -> None:
        self.spt = get_config_str(self.get_name(), SUFFIX_WXPUSHER_SPT, "").strip()
        if not re.fullmatch(r"SPT_[A-Za-z0-9_-]+", self.spt):
            raise ParamException("WxPusher requires one personal push token (SPT).")

    def send(self, message: Message) -> Tuple[bool, str]:
        content = message.render_message()
        if not content:
            return False, "WxPusher requires a title or body."
        try:
            response = requests.post(
                ENDPOINT,
                json={"spt": self.spt, "content": content, "contentType": 1},
                timeout=10,
                allow_redirects=False,
            )
            if response.status_code != 200:
                return False, "WxPusher request failed."
            result = response.json()
        except (requests.RequestException, ValueError, RecursionError):
            # The gateway may return this error to the caller. Keep upstream details private.
            return False, "WxPusher request failed or returned an invalid response."

        # The API can accept a request and still reject its recipient.
        targets = result.get("data") if _accepted(result) else None
        if not isinstance(targets, list) or len(targets) != 1 or not _accepted(targets[0]):
            return False, "WxPusher did not confirm acceptance."
        return True, ""
