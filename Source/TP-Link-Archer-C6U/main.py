import builtins
from time import sleep
from ping3 import ping

from Services.Notify import Notifier
from tplinkrouterc6u import (
    TplinkRouterProvider,
    # For routers like Archer BE3600, Archer BE230
    # Class for MR series routers which supports old firmwares with AES cipher CBC mode
    # Class for MR series routers which supports AES cipher GCM mode
    # Class for EX series routers which supports old firmwares with AES cipher CBC mode
    # Class for EX series routers which supports AES cipher GCM mode
    # For routers like TL-R470GP-AC
)
from logging import Logger

ROUTER = TplinkRouterProvider.get_client('http://192.168.2.1', 'Admin123')
logger=Logger('test')
HOME_DEVICES = {'iPhone', 'Redmi-12', 'POCO-X6-Pro-5G', 'A35-pol-zovatela-Selena-1986'}
devices_mapper = {'iPhone': 'Egor', 'Redmi-12': 'Katia', 'POCO-X6-Pro-5G': 'Me', 'A35-pol-zovatela-Selena-1986': 'Inna'}
# You may use client directly like
# router = TplinkRouter('http://192.168.0.1', 'password')
# You may also pass username if it is different and a logger to log errors as
# router = TplinkRouter('http://192.168.0.1','password','admin2', logger=logger)
# If you have the TP-link C5400X or similar, you can use the TplinkC5400XRouter class instead of the TplinkRouter class.
# Remember that the password for this router is different, here you need to use the web encrypted password.
# To get web encrypted password, read Web Encrypted Password section
# router = TplinkC5400XRouter('http://192.168.0.1','WebEncryptedPassword', logger=logger)

class ClientsInfo:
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
            # self.ping_device(ipaddr)
            # sleep(1)
            clients_statuses[name] = self.ping_device(ipaddr)
        # self.map_devices()
        print(self.clients_status)
        return clients_statuses

    def analyze_clients_statuses(self):
        new_clients_statuses = self.check_if_devices_active()
        print(f'Before: {self.clients_status}')
        print(f'After: {new_clients_statuses}')
        mismatched = {k: (self.clients_status[k], new_clients_statuses) for k in new_clients_statuses if k in self.clients_status and new_clients_statuses[k] != self.clients_status[k]}
        print(mismatched)
        self.clients_status = new_clients_statuses
        self.notify(mismatched)
        return new_clients_statuses

    def notify(self, data: dict):
        for k, v in data.items():
            message = f'{k}: {"At home" if v[-1] else "Gone"}'
            print(message)
            self.notifier.notify(message)

    def main_loop(self):
        while True:
            self.analyze_clients_statuses()
            sleep(600)


if __name__ == '__main__':
    ClientsInfo(ROUTER)
    # ClientsInfo.ping_device('192.168.2.104')

