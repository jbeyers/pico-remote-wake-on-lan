WIFI_SSID = "your-wifi-name"
WIFI_PASSWORD = "your-wifi-password"

# Each URL controls the corresponding machine.
TARGETS = {
    "https://example.com/wake/desktop": "00:11:22:33:44:55",
}

CHECK_INTERVAL = 30  # Seconds between polling cycles.
WOL_REPEATS = 3  # Number of magic packets per wake event.
