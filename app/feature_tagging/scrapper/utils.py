import time
import selenium
import shutil
from random import randint

from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options

from feature_tagging.scrapper.internet_connection import check_internet


def chrome_driver_install(option: selenium.webdriver.chrome.options) -> webdriver:
    """
    install chrome webdirver
    :param option: selenium.webdriver.chrome.options add some option setting
    :return: webdriver
    """

    try:
        driver = webdriver.Chrome(ChromeDriverManager().install(), chrome_options=option)
        return driver
    except Exception as e:
        time.sleep(randint(2, 5))
        return None


def lunch_webdriver(url: str, headless=False) -> selenium.webdriver:

    """
    lunch chrome webdriver and open the links that is provided as url argument
    and return selenium webdriver
    :param mode:
    :param url: website url
    :return: webdriver
    """

    # chorme_version = '90.0.4430'

    user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/ ' \
                 '90.0.4430.212 Safari/537.36 '

    print("User Agent String: ", user_agent)

    option = Options()

    # option.add_argument('--no-sandbox')  # Bypass OS security model
    option.add_argument('--disable-gpu')  # applicable to Windows os only

    option.add_argument('disable-infobars')
    option.add_argument("--disable-extensions")
    option.add_argument('start-maximized')

    option.add_argument('--disable-blink-features=AutomationControlled')
    option.add_argument("--window-size=1920x1080")

    option.add_argument("--window-size=1920x1080")

    option.add_argument(f'user-agent={user_agent}')

    if headless:
        option.add_argument("--headless")

    print("checking for Internet...")
    check_internet()
    driver = chrome_driver_install(option)

    while driver is None:
        print("try to Download chrome_driver..")
        driver = chrome_driver_install(option)
    try:
        driver.get(url)
        time.sleep(randint(1, 3))
    except Exception as e:
        pass

    return driver


def save_image(response, out_path):
    try:
        with open(out_path, 'wb') as out_file:
            shutil.copyfileobj(response.raw, out_file)
        return 'done'
    except Exception as e:
        print(f'Exception While Save Image : {e}')
        return 'error'


def sep_info_from_link(url):
    cat = url.split('::')[0]
        # filter = url.split('::')[1]
        # label = url.split('::')[2]
    url = url.split('::')[1]
    return url, cat

# def empty_all_queues():
#     """
#     get the dict_feat from redis queue (dict_feat queue)
#     and insert dict_feat into database
#     :return: bool
#     """
#     l = ["justhonk_ad_links",
#          "nowratoyota_url_ad_links",
#          "process_id",
#          "illawarratoyota_ad_links",
#          "pickles_ad_links",
#          "elnford_ad_links",
#          "meltontoyota_ad_links",
#          "others_ad_links",
#          "dict_feat",
#          "leongathaford_url_ad_links",
#          "grandprix_ad_links",
#          "others_ad_links_not_fetched",
#          "memory_based_process_id",
#          "toyota_url_ad_links",
#          "klosterford_ad_links",
#          "autotrader_url_ad_links",
#
#          'carsales_ad_links', 'carsguide_ad_links', 'gumtree_ad_links', 'pickles_ad_links',
#          'carsales_ad_links_not_fetched',
#          'search_queue_gumtree',
#          'search_queue_carsales',
#          'search_queue_others',
#          'search_queue_carsguide',
#          'search_queue_pickles'
#          ]
#     # l =['search_queue_gumtree']
#     for i in l:
#         print(i)
#
#         dict_feat_queue = RedisQueue(i)
#         while not dict_feat_queue.empty():
#             dict = dict_feat_queue.get()
#
#         print(f'{i} Queue got Empty')
#






