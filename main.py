import binascii
from machine import Pin
import network
import requests
import socket
import time


led = Pin("LED", Pin.OUT, value=0)


def flash_led(count):
    try:
        for _ in range(count):
            led.on()
            time.sleep(0.15)
            led.off()
            time.sleep(0.15)
    finally:
        led.off()


def connect_wifi(wlan, ssid, password):
    if wlan.isconnected():
        return True
    wlan.disconnect()
    wlan.connect(ssid, password)
    for _ in range(20):
        if wlan.isconnected():
            return True
        if wlan.status() < 0:
            break
        time.sleep(1)
    return wlan.isconnected()


def url_available(url):
    flash_led(1)
    response = None
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except Exception as error:
        print("URL check failed:", url, error)
        return False
    finally:
        if response is not None:
            response.close()


def parse_mac(mac):
    address = binascii.unhexlify(mac.replace(":", "").replace("-", ""))
    if len(address) != 6:
        raise ValueError("MAC address must contain six hexadecimal bytes")
    return address


def send_wake_packet(address, repeats):
    packet = b"\xff" * 6 + address * 16
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Pico W permits broadcasts without SO_BROADCAST on firmware lacking it.
        if hasattr(socket, "SO_BROADCAST"):
            udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(repeats):
            udp.sendto(packet, ("255.255.255.255", 9))
    finally:
        udp.close()


def check_targets(targets, sent, repeats):
    available = set()
    for url, address in targets.items():
        if url_available(url):
            available.add(address)

    sent.intersection_update(available)
    for address in available - sent:
        time.sleep(0.4)
        flash_led(3)
        try:
            send_wake_packet(address, repeats)
        except OSError as error:
            print("Wake-on-LAN send failed:", error)
        else:
            sent.add(address)


def main():
    import config

    if config.CHECK_INTERVAL <= 0:
        raise ValueError("CHECK_INTERVAL must be positive")
    if not isinstance(config.WOL_REPEATS, int) or config.WOL_REPEATS < 1:
        raise ValueError("WOL_REPEATS must be a positive integer")
    targets = {url: parse_mac(mac) for url, mac in config.TARGETS.items()}
    sent = set()
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    while True:
        time.sleep(config.CHECK_INTERVAL)
        try:
            if not connect_wifi(wlan, config.WIFI_SSID, config.WIFI_PASSWORD):
                print("Wi-Fi unavailable; retrying next cycle")
                continue
        except OSError as error:
            print("Wi-Fi connection failed:", error)
            continue
        check_targets(targets, sent, config.WOL_REPEATS)


if __name__ == "__main__":
    main()
