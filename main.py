from __future__ import annotations

import sys
import builtins
import time
sys.path.append('TP-Link-Archer-C6U')

from tplinkrouterc6u import TplinkRouterProvider
from ping3 import ping
from Services.Notify import Notifier
from time import sleep

ROUTER = TplinkRouterProvider.get_client('http://192.168.2.1', 'Admin123')
HOME_DEVICES = {'iPhone', 'Redmi-12', 'POCO-X6-Pro-5G', 'A35-pol-zovatela-Selena-1986'}
devices_mapper = {'iPhone': 'Egor', 'Redmi-12': 'Katia', 'POCO-X6-Pro-5G': 'Me', 'A35-pol-zovatela-Selena-1986': 'Inna'}


class HomePresenceChecker:
    original_print = builtins.print

    def __init__(self, router):
        self.router = router or ROUTER
        builtins.print = self.custom_print
        self.authorize()
        self.notifier = Notifier('https://ntfy.sh/home_presence')
        self.clients_status = {}
        self.host_mapper = dict()
        self.map_devices()
        self.check_if_devices_active()
        self.main_loop()

    def authorize(self):
        self.router.authorize()

    def custom_print(self, *args, **kwargs):
        import datetime
        time_str = datetime.datetime.now().strftime("[%H:%M:%S]")
        self.original_print(time_str, *args, **kwargs)

    def map_devices(self):
        status = self.router.get_status()
        for device in status.devices:
            if device.hostname in HOME_DEVICES:
                self.host_mapper[devices_mapper[device.hostname]] = device.ipaddr
                print(f"{device.macaddr} {device.ipaddr:16s} {device.hostname:36} {device.type:12}")
        self.router.logout()

    @staticmethod
    def ping_device(ipaddr):
        device_active = ping(ipaddr, timeout=2)
        return device_active not in (None, False)

    def check_if_devices_active(self):
        clients_statuses = dict()
        for name, ipaddr in self.host_mapper.items():
            clients_statuses[name] = self.ping_device(ipaddr)
        # print(self.clients_status)
        return clients_statuses

    def analyze_clients_statuses(self):
        new_clients_statuses = self.check_if_devices_active()
        # print(f'Before: {self.clients_status}')
        # print(f'After: {new_clients_statuses}')
        mismatched = {key: (self.clients_status[key], new_clients_statuses[key]) for key in self.clients_status if self.clients_status[key] != new_clients_statuses[key]}
        # print(mismatched)
        self.clients_status = new_clients_statuses
        self.notify(mismatched)
        return new_clients_statuses

    def notify(self, data: dict | str):
        if isinstance(data, dict):
            for k, v in data.items():
                message = f'{k}: {"At home" if v[-1] else "Gone"}'
                print(message)
                self.notifier.notify(message)
        else:
            self.notifier.notify(data)

    def main_loop(self):
        self.notify('Start')
        while True:
            self.analyze_clients_statuses()
            sleep(300)

if __name__ == '__main__':
        HomePresenceChecker(ROUTER)
