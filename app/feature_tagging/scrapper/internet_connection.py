### internet connection check

import time
from random import randint
import urllib.request


def internet_on() -> bool:
    '''
    ping the google.com for checking the internet connnection
    if True internet is connected else not connected

    :return: True internet is connected else not connected
    '''
    try:

        google_ip = 'google.com'
        urllib.request.urlopen('https://' + google_ip, timeout=randint(1,3))
        return True
    except Exception as err:
        return False


def check_internet():
    while not internet_on():
        print("Try to connect...")
        time.sleep(randint(1, 3))
    else:
        print("internet is connected")

