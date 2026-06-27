import requests


class Notifier:
    def __init__(self, url: str):
        self.url = url

    def notify(self, data: str):
        requests.post(self.url, data=data.encode('utf-8'))