# pico-remote-wake-on-lan
Lets a Pi Pico send wake-on-lan packets to a lan machine based on finding a URL on the internet.

## Setup (Pico W)

1. Install current MicroPython firmware for the Raspberry Pi Pico W.
2. Ensure the MicroPython `requests` package is installed on the Pico (for
   example, run `import mip; mip.install("requests")` in its REPL while connected
   to Wi-Fi). This is the MicroPython package, not the desktop Python package.
3. Copy `config.example.py` to `config.py` and edit the Wi-Fi credentials,
   `TARGETS` URL-to-MAC mapping, `CHECK_INTERVAL` (positive seconds), and
   `WOL_REPEATS` (positive integer). `config.py` is gitignored; do not commit it.
   MAC addresses may use colons, hyphens, or no separators.
4. Transfer `main.py` and your private `config.py` to the Pico's filesystem,
   then reset it. `main.py` runs automatically on boot.

The Pico waits `CHECK_INTERVAL` seconds before each polling cycle, including
the first. It connects/reconnects to Wi-Fi and checks each URL with a 10-second
socket timeout. Configure final destination URLs: the MicroPython `requests`
package follows redirects and may drop the timeout on redirected requests,
which can stall polling. HTTP **200** triggers a wake, even with an empty body.
Other statuses and request failures count as unavailable. Responses are closed
after each check.

The onboard LED flashes once before each URL check. It flashes three more
times after a short pause immediately before each Wake-on-LAN send attempt,
not on subsequent checks of an already-woken machine. These three flashes
indicate an attempt, not confirmed delivery; failed sends are retried with
the same signal next cycle. LED flashes add a small delay to polling.

For each newly available machine, it broadcasts `WOL_REPEATS` standard magic
packets to UDP port 9 on the local Wi-Fi network. It will not wake that machine
again until a polling cycle finds it unavailable and a later cycle finds it
available again. If multiple URLs map to the same MAC, the machine remains
available while any of those URLs returns 200. Send failures are retried on the
next cycle. Tracking is in RAM, so restarting the Pico resets it.

Polling is sequential; network checks and Wi-Fi connection time are additional
to the configured delay. A Wi-Fi outage skips the cycle without clearing wake
tracking. An unavailable/available transition must be observed by polling.

Enable Wake-on-LAN in each target's firmware/OS and leave its network adapter
powered. The Pico and target must share a LAN that permits UDP broadcasts
(guest Wi-Fi/client isolation may block them). Use trusted trigger URLs; anyone
able to make a configured URL return 200 can cause its target to wake.
MicroPython's `requests` package disables TLS certificate verification by
default, so HTTPS alone does not protect triggers against network attackers.
