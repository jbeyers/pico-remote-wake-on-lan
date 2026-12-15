import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, call, patch


class LedTests(unittest.TestCase):
    def setUp(self):
        self.led = Mock()
        self.requests = Mock()
        self.time = Mock()
        modules = {
            "machine": Mock(Pin=Mock(return_value=self.led)),
            "network": Mock(),
            "requests": self.requests,
            "time": self.time,
        }
        spec = importlib.util.spec_from_file_location(
            "pico_main", Path(__file__).resolve().parents[1] / "main.py"
        )
        self.main = importlib.util.module_from_spec(spec)
        with patch.dict("sys.modules", modules):
            spec.loader.exec_module(self.main)

    def test_http_200_check_alone_flashes_once(self):
        response = Mock(status_code=200)
        self.requests.get.return_value = response
        events = Mock()
        events.attach_mock(self.led.on, "on")
        events.attach_mock(self.led.off, "off")
        events.attach_mock(self.requests.get, "get")
        events.attach_mock(response.close, "close")

        self.assertTrue(self.main.url_available("https://example.com/wake"))

        self.assertEqual(
            events.mock_calls,
            [
                call.on(), call.off(), call.off(),
                call.get("https://example.com/wake", timeout=10),
                call.close(),
            ],
        )

    def test_non_200_and_request_failure_only_flash_once(self):
        for status in (404, 500, None):
            with self.subTest(status=status):
                self.led.reset_mock()
                self.requests.reset_mock()
                response = Mock(status_code=status)
                self.requests.get.return_value = response
                self.requests.get.side_effect = (
                    OSError("connection failed") if status is None else None
                )
                with patch("builtins.print"):
                    self.assertFalse(self.main.url_available("https://example.com"))
                self.led.on.assert_called_once()
                self.assertEqual(self.led.mock_calls[-1], call.off())
                if status is not None:
                    response.close.assert_called_once()

    def test_repeated_detection_only_flashes_three_before_first_wake(self):
        self.requests.get.return_value = Mock(status_code=200)
        targets = {"https://example.com": b"\x00\x11\x22\x33\x44\x55"}
        sent = set()
        with patch.object(self.main, "send_wake_packet") as send:
            with patch.object(
                self.main, "flash_led", wraps=self.main.flash_led
            ) as flash:
                events = Mock()
                events.attach_mock(flash, "flash")
                events.attach_mock(send, "send")
                self.main.check_targets(targets, sent, 3)
                self.main.check_targets(targets, sent, 3)
                self.assertEqual(
                    events.mock_calls,
                    [
                        call.flash(1),
                        call.flash(3),
                        call.send(targets["https://example.com"], 3),
                        call.flash(1),
                    ],
                )
            send.assert_called_once_with(targets["https://example.com"], 3)
        self.assertEqual(self.led.on.call_count, 5)

    def test_failed_send_flashes_again_on_retry(self):
        self.requests.get.return_value = Mock(status_code=200)
        targets = {"https://example.com": b"\x00\x11\x22\x33\x44\x55"}
        sent = set()
        with patch.object(
            self.main, "send_wake_packet", side_effect=[OSError("send failed"), None]
        ) as send, patch("builtins.print"):
            self.main.check_targets(targets, sent, 3)
            self.assertEqual(sent, set())
            self.main.check_targets(targets, sent, 3)
            self.assertEqual(send.call_count, 2)
        self.assertEqual(sent, set(targets.values()))
        self.assertEqual(self.led.on.call_count, 8)

    def test_interrupted_flash_leaves_led_off(self):
        self.time.sleep.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.main.flash_led(3)
        self.assertEqual(self.led.mock_calls, [call.on(), call.off()])


if __name__ == "__main__":
    unittest.main()
