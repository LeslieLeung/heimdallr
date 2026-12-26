import os
import unittest
from unittest.mock import patch

import requests

from heimdallr.channel.factory import build_channel, build_message
from heimdallr.exception import ParamException
from heimdallr.group.group import Group


class WxPusherTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(
                os.environ,
                {"testgroup_ENABLED_CHANNELS": "phone", "phone_TYPE": "wxpusher", "phone_WXPUSHER_SPT": "SPT_example"},
            )
        )
        self.post = self.enterContext(patch("heimdallr.channel.wxpusher.requests.post"))
        self.response = self.post.return_value
        self.response.status_code = 200
        self.response.json.return_value = {"code": 1000, "data": [{"code": 1000, "success": True}]}
        self.channel = build_channel("phone")
        self.message = build_message("phone", "Backup", "Done")

    def test_group_and_plain_text(self):
        group = Group("testgroup")
        group.activate()
        (channel,) = group.channels
        message = build_message("phone", "备份", "完成 & <ok>", msg_type="text", attach="ignored")
        self.assertEqual(channel.send(message), (True, ""))
        self.post.assert_called_once_with(
            "https://wxpusher.zjiecode.com/api/send/message/simple-push",
            json={"spt": "SPT_example", "content": "备份\n完成 & <ok>", "contentType": 1},
            timeout=10,
            allow_redirects=False,
        )

    def test_single_field_or_empty(self):
        for title, body in (("Alert", ""), ("", "Alert")):
            self.assertEqual(build_message("phone", title, body).render_message(), "Alert")
        self.assertFalse(self.channel.send(build_message("phone", "", " "))[0])
        self.post.assert_not_called()

    def test_invalid_token(self):
        for token in ("", "SPT_", "wrong", "SPT_one,SPT_two", "SPT_a b"):
            with self.subTest(token=token), patch.dict(os.environ, {"phone_WXPUSHER_SPT": token}):
                with self.assertRaises(ParamException):
                    build_channel("phone")
        self.post.assert_not_called()

    def test_reject_missing_or_failed_recipient(self):
        ok = {"code": 1000}
        for result in (
            None,
            [],
            {"code": 1001, "msg": "SPT_example", "data": [ok]},
            {"code": 1000, "success": False, "data": [ok]},
            {"code": 1000, "data": []},
            {"code": 1000, "data": [ok, ok]},
            {"code": 1000, "data": [{"code": 1001}]},
            {"code": 1000, "data": [{"code": 1000, "success": False}]},
        ):
            with self.subTest(result=result):
                self.response.json.return_value = result
                self.assert_failure()

    def test_redirect_invalid_json_and_timeout(self):
        self.response.status_code = 307
        self.assert_failure()
        self.response.json.assert_not_called()
        self.response.status_code = 200
        self.response.json.side_effect = ValueError("SPT_example")
        self.assert_failure()
        self.post.side_effect = requests.Timeout("SPT_example")
        self.assert_failure()

    def assert_failure(self):
        success, error = self.channel.send(self.message)
        self.assertFalse(success)
        self.assertTrue(error)
        self.assertNotIn("SPT_example", error)
