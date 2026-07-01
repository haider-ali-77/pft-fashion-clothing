import time
import configparser
import ast
import re
import math
import uuid
import json
import os
import requests
import http.cookiejar as cookiejar

from threading import Lock
from random import randint

from feature_tagging.scrapper.utils import lunch_webdriver, save_image
from feature_tagging.scrapper.redis_queue import RedisQueue
from feature_tagging.scrapper.internet_connection import check_internet
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

lock = Lock()

class FarFetch:

    def __init__(self, mode, website_name, r_queue, dict_queue=None, cat=None, url=None):
        self.mode = mode
        self.website_name = website_name
        self.cat = cat
        if 'links' in self.mode:
            print("links")

            config = configparser.ConfigParser(interpolation=None)
            config.read('configs/config.ini')
            # self.cat = cat
            self.url = url
            self.images_per_page = ast.literal_eval(config.get(self.website_name, "images_per_page"))
            self.urls = ast.literal_eval(config.get(self.website_name, "urls"))
            self.img_tag = ast.literal_eval(config.get(self.website_name, "img_tag"))
            self.img_src = ast.literal_eval(config.get(self.website_name, "img_src"))

            self.product_urls_tag = ast.literal_eval(config.get(self.website_name, "product_urls_tag"))
            self.product_href = ast.literal_eval(config.get(self.website_name, "product_href"))

        if 'details' in self.mode:
            config = configparser.ConfigParser(interpolation=None)
            config.read('configs/config.ini')

            self.driver = lunch_webdriver(url='https://www.google.com/', headless=True)
            self.data_path = ast.literal_eval(config.get(self.website_name, "data_path"))
            print(self.data_path)

            self.ext = ast.literal_eval(config.get(self.website_name, "ext"))
            print(self.ext)
            self.dict_queue = dict_queue

        self.r_queue=r_queue

        self.not_fetch = RedisQueue('not_fetch_ad_links')

    def scroll_down(self, driver):
        """
        complete scroll down the webpage
        :param driver:
        :return: selenium web driver
        """
        speed = 24
        current_scroll_position, new_height = 0, 1
        try:
            while current_scroll_position <= new_height:
                current_scroll_position += speed
                driver.execute_script("window.scrollTo(0, {});".format(current_scroll_position))
                new_height = driver.execute_script("return document.body.scrollHeight")
            time.sleep(randint(2, 6))
            return driver
        except Exception as e:
            print(f'Exception while scrolling web page: {e}')
            return driver

    def total_pages_available(self, driver):
        """
        Calculate the total number of pages to be fetched
        :param driver: selenium webdriver
        :return: int: total number_of_pages
        """
        total_add_xpath = '//div[@data-testid="page-number"]'
        try:
            number_of_pages = WebDriverWait(driver, randint(0, 2)).until(
                EC.presence_of_element_located((By.XPATH, total_add_xpath)))

            number_of_pages = number_of_pages.text
            print(f'text : {number_of_pages}')
            number_of_pages = number_of_pages.split('of')[1]
            print(f'number of page : {number_of_pages}')
            number_of_pages = re.findall(r"[0-9,]+", number_of_pages)
            number_of_pages = re.sub("[^\d\.]", "", number_of_pages[0])  # remove comma
            number_of_pages = int(number_of_pages)
        except Exception as e:
            print("exception: during fetching Styles: ", e)
            number_of_pages = 1
        return number_of_pages

    def sep_info_from_link(self, url):
        """
        Separate the string into category and URL
        :param url: str: e.g 'jeans::website link'
        :return: tuple
        """
        cat = url.split('::')[0]
        url = url.split('::')[1]
        return url, cat

    def fetch_links(self, driver):
        """
        Fetches the item links from the webpage and returns them into a list
        :param driver: selenium web driver
        :return: list contains item urls
        """

        links = []

        try:
            ids = WebDriverWait(driver, randint(2, 5)).until(
                EC.presence_of_all_elements_located((By.XPATH, self.product_urls_tag)))
            print(f'Total links {len(ids)}')

            for element in ids:
                ad_links = element.get_attribute(self.product_href)
                links.append(ad_links)
        except Exception as e:
            print(f'Exception While Fetching Images Url: {e}')

        return links

    def fetch_links_from_all_next_pages(self, driver, url, category):
        """
        This method goes through all the  pages and fetches the links
        stored the fetched links into the redis queue
        :param driver:
        :param url:
        :return: return the dataframe
        """

        completed = False
        page = 1

        # driver = lunch_webdriver(url=url.format(page=page))
        try:
            time.sleep(randint(2, 10))
            driver.get(url=url.format(page=page))
            print(f'Load Driver')
        except Exception as e:
            print(f'Exception While get driver : {e}')

        driver = self.scroll_down(driver)
        number_of_pages = self.total_pages_available(driver)

        print(f'Number Of Pages : {number_of_pages}')

        while not completed:
            check_internet()
            try:

                links = self.fetch_links(driver)
                # print(f'links {links}')
                print("Length of links: ", len(links))
                for i in range(len(links)):
                    link = category+'::'+links[i]
                    self.r_queue.put(link)

                if page >= number_of_pages:
                # if page==2:
                    completed = True

                page += 1
                next_link = url.format(page=page)
                print(f'next_link :{next_link}')
                try:
                    time.sleep(randint(2, 10))
                    driver.get(next_link)
                    print(f'Load Driver')
                except Exception as e:
                    print(f'Exception While get driver : {e}')

                time.sleep(randint(2, 10))

            except Exception as e:
                driver.refresh()
                time.sleep((randint(2, 5)))
                print(f'Exception {e}')

        # driver.quit()
        print("Done")
        return driver

    def sleeves_type(self, f_text,dict_feat):
        """
        This method fetches the sleeves type of the item and returns it
        :param f_text: (str) string from which fetch the sleeve type
        :return: (str) sleeve type
        """
        f_list = f_text.split()

        sleeves = None
        if dict_feat['category'] == 'jumpsuits_playsuits':
            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'
            elif 'strap' in f_text.lower():
                sleeves = 'strappy'
            elif 'cap-sleeve' in f_text.lower() or 'cap sleeve' not in f_text.lower():
                sleeves = 'cap-sleeves'

            elif 'short-sleeve' in f_text.lower() or 'short sleeve' in f_text.lower():
                sleeves = 'short-sleeves'

            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            elif 'long-sleeve' in f_text.lower() or 'long sleeve' in f_text.lower():
                sleeves = 'long-sleeves'
            elif 'puff' in f_text.lower():
                if 'quarter' in f_text.lower() and 'puff' not in f_text.lower():
                    sleeves = 'three-quarter-puff-sleeves'

                elif 'short' in f_text.lower() and 'puff' not in f_text.lower():
                    sleeves = 'short-puff-sleeves'
                elif 'long' in f_text.lower() and 'puff' in f_text.lower():
                    sleeves = 'long-puff-sleeves'
                else:
                    sleeves = None
            elif 'stand-up' in f_text.lower() or 'stand up' in f_text.lower():
                sleeves = 'standup-collar'

            return sleeves

        if dict_feat['category'] == 'jumpers_cardigans':
            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'
            elif 'short-sleeve' in f_text.lower() or 'short sleeve' in f_text.lower():
                sleeves = 'short-sleeves'
            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            elif 'long-sleeve' in f_text.lower() or 'long sleeve' in f_text.lower():
                sleeves = 'long-sleeves'

            elif 'raglan' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'raglan-sleeves'
            return sleeves

        if dict_feat['category'] == 'jackets':

            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'

            elif 'long-sleeve' in f_text.lower() or 'long sleeve' in f_text.lower().strip():
                sleeves = 'long-sleeves'

            elif 'short-sleeve' in f_text.lower() or 'short sleeve' in f_text.lower():
                sleeves = 'short-sleeves'

            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            return sleeves

        if dict_feat['category'] == 'sweatshirts':

            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'

            elif 'long-sleeve' in f_text.lower() or 'long sleeve' in f_text.lower().strip():
                sleeves = 'long-sleeves'

            elif 'short-sleeve' in f_text.lower() or 'short sleeve' in f_text.lower():
                sleeves = 'short-sleeves'

            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            elif 'raglan' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'raglan-sleeves'
            return sleeves

        if dict_feat['category'] == 't-shirts':

            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'

            elif 'tank top' in f_text.lower() or 'tank-top' in f_text.lower():
                sleeves = 'tank-top'

            elif 'long-sleeve' in f_text.lower() or 'long sleeve' in f_text.lower().strip():
                sleeves = 'long-sleeves'

            elif 'short-sleeve' in f_text.lower() or 'short sleeve' in f_text.lower():
                sleeves = 'short-sleeves'
            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            elif 'cap-sleeve' in f_text.lower() or 'cap sleeve' not in f_text.lower():
                sleeves = 'cap-sleeves'

            elif 'raglan' in f_text.lower():
                sleeves = 'raglan-sleeves'

            elif 'cold-shoulder' in f_text.lower() or 'cold shoulder' not in f_text.lower():
                sleeves = 'cold-shoulders'

            elif 'puff' in f_text.lower():
                if 'quarter' in f_text.lower() and 'puff' not in f_text.lower():
                    sleeves = 'three-quarter-puff-sleeves'

                elif 'short' in f_text.lower() and 'puff' not in f_text.lower():
                    sleeves = 'short-puff-sleeves'
                elif 'long' in f_text.lower() and 'puff' in f_text.lower():
                    sleeves = 'Long-puff-sleeves'
                else:
                    sleeves = None
            return sleeves

        if dict_feat['category'] == 'dresses':

            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'
            elif 'strap' in f_text.lower():
                sleeves = 'strappy'
            elif 'long' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'long-sleeves'
            elif 'short' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'short-sleeves'
            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            elif 'cap' in f_text.lower() and 'sleeve' not in f_text.lower():
                sleeves = 'cap-sleeves'
            elif 'one' in f_text.lower() or 'one-shoulder' in f_text.lower():
                sleeves = 'one-sleeve'
            elif 'puff' in f_text.lower():

                if 'quarter' in f_text.lower():
                    sleeves = 'three-quarter-puff-sleeves'

                elif 'short' in f_text.lower():
                    sleeves = 'short-puff-sleeves'
                elif 'long' in f_text.lower() and 'puff' in f_text.lower():
                    sleeves = 'long-puff-sleeves'
                else:
                    sleeves = 'None'
            return sleeves

        if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses'\
                or dict_feat['category'] == 'shirts':
            if 'sleeveless' in f_text.lower():
                sleeves = 'sleeveless'
            elif 'strap' in f_text.lower():
                sleeves = 'strappy'
            elif 'long' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'very-long'
            elif 'short' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'short-sleeves'
            elif 'three' in f_text.lower() and 'quarter' in f_text.lower() and 'sleeve' in f_text.lower():
                sleeves = 'three-quarter-sleeves'

            elif 'cap' in f_text.lower() and 'sleeve' not in f_text.lower():
                sleeves = 'cap-sleeves'
            elif 'puff' in f_text.lower():
                if 'quarter' in f_text.lower() and 'puff' not in f_text.lower():
                    sleeves = 'three-quarter-puff-sleeves'

                elif 'short' in f_text.lower() and 'puff' not in f_text.lower():
                    sleeves = 'short-puff-sleeves'
                elif 'long' in f_text.lower() and 'puff' in f_text.lower():
                    sleeves = 'long-puff-sleeves'
                else:
                    sleeves = 'puff-sleeves'
        # else:
        #     if len(f_list) == 2:
        #         for i, w in enumerate(f_list):
        #             print(f'{i}: {w}')
        #             if 'sleeves' in w.lower():
        #                 sleeves = f_list[i-1]
        #             if 'straps' in w.lower():
        #                 sleeves = f_list[i-1]
        #
        #     if len(f_list) == 1:
        #         if 'sleeveless' in f_text.lower():
        #             sleeves = 'sleeveless'
        #         if 'strapless' in f_text.lower():
        #             sleeves = 'strapless'
        #
        #     if len(f_list) > 2:
        #         if 'quarter' in f_text.lower() and 'puff' in f_text.lower():
        #             sleeves = 'three-quarter-puff'
        #         if 'quarter' in f_text.lower() and 'puff' not in f_text.lower():
        #             sleeves = 'three-quarter'
        #
        #     if 'short' in f_text.lower() and 'puff' not in f_text.lower():
        #         sleeves = 'short'
        #     if 'short' in f_text.lower() and 'puff' in f_text.lower():
        #         sleeves = 'short-puff'
        #     if 'one' in f_text.lower() or 'one-shoulder' in f_text.lower():
        #         sleeves = 'one-sleeve'
        return sleeves

    def neck_style(self, f_text, dict_feat):
        """
        This method fetches the neckline of the item and returns it
        :param f_text: (str) string from which fetch the neckline
        :return: (str) neckline
        """
        neck = None
        f_list = f_text.split()

        if dict_feat['category'] == 'jumpers_cardigans':
            if 'turtle' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'turtleneck'
            elif 'hood' in f_text.lower():
                neck = 'hoodie'
            elif 'v-neck' in f_text.lower() or 'v--neck' in f_text.lower():
                neck = 'v-neck'
            elif 'cardigan' in f_text.lower():
                neck = 'cardigan'
            elif 'crew' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'crew-neck'

            elif 'cowl' in f_text.lower() or 'neck' in f_text.lower():
                neck = 'cowl-neck'

            elif 'button' in f_text.lower() or 'placket' in f_text.lower():
                neck = 'buttoned-placket'
            elif 'stand-up' in f_text.lower() or 'stand up' in f_text.lower():
                neck = 'standup-collar'
            return neck

        if dict_feat['category'] == 'sweatshirts':
            if 'v-neck' in f_text.lower() or 'v--neck' in f_text.lower():
                neck = 'v-neck'

            elif 'round-neck' in f_text.lower() or 'round neck' in f_text.lower():
                neck = 'round-neck'
            elif 'shawl' in f_text.lower() and 'collar' in f_text.lower():
                p = 'shawl-collar'

            elif 'turtle' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'turtleneck'

            elif 'scoop' in f_text.lower() or 'neck' in f_text.lower():
                neck = 'scoop-neck'

            elif 'cowl' in f_text.lower() or 'neck' in f_text.lower():
                neck = 'cowl-neck'

            elif 'crew' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'crew-neck'
            return neck

        if dict_feat['category'] == 't-shirts':
            if 'v-neck' in f_text.lower() or 'v--neck' in f_text.lower():
                neck = 'v-neck'

            elif 'round-neck' in f_text.lower() or 'round neck' in f_text.lower():
                neck = 'round-neck'

            elif 'polo' in f_text.lower():
                neck = 'polo'

            elif 'henley' in f_text.lower():
                neck = 'henley'

            elif 'scoop-neck' in f_text.lower() or 'scoop neck' in f_text.lower():
                neck = 'scoop-neck'

            elif 'cowl-neck' in f_text.lower() or 'cowl neck' in f_text.lower():
                neck = 'cowl-neck'

            elif 'boat-neck' in f_text.lower() or 'boat neck' in f_text.lower():
                neck = 'boat'

            elif 'off the shoulder' in f_text.lower() or 'off-the-shoulder' in f_text.lower()\
                    or 'off-shoulder' in f_text.lower() or 'off shoulder' in f_text.lower():
                neck = 'off-shoulders'

            elif 'singlet' in f_text.lower():
                neck = 'singlet'

            elif 'stand-up' in f_text.lower() or 'stand up' in f_text.lower():
                neck = 'standup-collar'
            return neck

        if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses' \
                or dict_feat['category'] == 'shirts':
            if 'v-neck' in f_text.lower() or 'v--neck' in f_text.lower():
                neck= 'v-neck'

            elif 'round' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'round-neck'

            elif 'scoop' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'scoop-neck'

            elif 'turtle' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'turtle-neck'

            elif 'mock' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'turtle-neck'

            elif 'hood' in f_text.lower():
                neck = 'hoodie'

            elif 'off the shoulder' in f_text.lower() or 'off-the-shoulder' in f_text.lower()\
                    or 'off-shoulder' in f_text.lower() or 'off shoulder' in f_text.lower():
                neck = 'off-the-shoulder'

            elif 'crew' in f_text.lower():
                neck = 'crew'

            elif 'boat' in f_text.lower():
                neck = 'boat'
            elif 'stand-up' in f_text.lower() or 'stand up' in f_text.lower():
                neck = 'standup-collar'
            return neck

        if dict_feat['category'] == 'dresses':

            if 'v-neck' in f_text.lower() or 'v--neck' in f_text.lower():
                neck= 'v-neckline'

            elif 'square' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'square-neckline'

            elif 'halter' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'halter-neckline'

            elif 'sweetheart' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'sweetheart-neckline'

            elif 'scoop' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'scoop-neckline'

            elif 'turtle' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'turtle-neckline'

            elif 'polo' in f_text.lower():
                neck = 'polo-neckline'

            elif 'stand-up' in f_text.lower() or 'stand up' in f_text.lower():
                neck = 'standup-collar'

            elif 'shirt' in f_text.lower():
                neck = 'shirt-collar'

            elif 'crew' in f_text.lower() or 'tunic' in f_text.lower():
                neck = 'tunic-neckline'

            elif 'high' in f_text.lower() and 'neck' in f_text.lower():
                neck = 'high-neck'
            return neck
        # else:
        #
        #     if len(f_list) == 1:
        #         neck = f_list[0].lower()
        #     if len(f_list) == 2:
        #         for i, w in enumerate(f_list):
        #             neck = f_text.lower()
        return neck

    def silhouette_style(self, f_text, dict_feat):
        """
        This method fetches the style of the item and returns it
        :param f_text: (str) string from which fetch the style
        :param dict_feat: (dict) feature dictionary
        :return: (str) style
        """
        f_list = f_text.split()
        style = None
        if dict_feat['category'] == 'dungarees':
            if 'denim' in f_text.lower() and 'dungare' in f_text.lower():
                style = 'denim'

            elif 'corduroy' in f_text.lower() and 'dungare' in f_text.lower():
                style= 'corduroy'

            elif 'leather' in f_text.lower() and 'dungare' in f_text.lower():
                style= 'leather'

            elif 'graphic' in f_text.lower() and 'dungare' in f_text.lower():
                style= 'graphic'

            elif 'floral' in f_text.lower() and 'dungare' in f_text.lower():
                style= 'floral'
            elif 'strip' in f_text.lower() and 'dungare' in f_text.lower():
                style = 'stripes'
            elif 'polka-dots' in f_text.lower() and 'dungare' in f_text.lower():
                style = 'polka-dots'
            elif 'velvet' in f_text.lower() and 'dungare' in f_text.lower():
                style = 'velvet'

            return style

        if dict_feat['category'] == 'shorts':
            if 'hot' in f_text.lower() and 'pant' in f_text.lower():
                style = 'Hot-pants'

            elif 'daisy' in f_text.lower():
                style = 'daisy-dukes'
            elif 'regular' in f_text.lower():
                style = 'regular'
            elif 'bermuda' in f_text.lower():
                style = 'bermuda'
            elif 'culotte' in f_text.lower():
                style = 'culotte'
            elif 'pedal' in f_text.lower() and 'pusher' in f_text.lower():
                style = 'pedal-pushers'
            elif 'capri' in f_text.lower() and 'short' in f_text.lower():
                style = 'capris'
            elif 'athletic' in f_text.lower() and 'short' in f_text.lower():
                style = 'athletic-shorts'
            elif 'denim' in f_text.lower() and 'short' in f_text.lower():
                style = 'denim'
            elif 'houndstooth' in f_text.lower() and 'short' in f_text.lower():
                style = 'houndstooth'
            elif 'velvet' in f_text.lower() and 'short' in f_text.lower():
                style = 'velvet'
            return style

        if dict_feat['category'] == 'skirts':
            if 'circle' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'circle'

            elif 'skort' in f_text.lower():
                style = 'skorts'
            elif 'bubble' in f_text.lower() and 'skirt' in f_text.lower():
                style= 'bubble-hem'

            elif 'pleated' in f_text.lower() and 'skirt' in f_text.lower():
                style= 'pleated'

            elif 'bell' in f_text.lower() and 'skirt' in f_text.lower():
                style= 'bell'

            elif 'full' in f_text.lower() and 'skirt' in f_text.lower():
                style= 'full'
            elif 'a-line' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'a-line'
            elif 'pencil' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'pencil'
            elif 'jean' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'jean'
            elif 'high-low' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'high-low'
            elif 'fit' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'fitted'
            elif 'straight' in f_text.lower() and 'skirt' in f_text.lower():
                style = 'straight'
            return style

        if dict_feat['category'] == 'jumpsuits_playsuits':
            if 'boiler' in f_text.lower():
                style = 'boiler'
            elif 'bardot' in f_text.lower():
                style = 'bardot'
            return style

        if dict_feat['category'] == 'sweatshirts':
            if 'hooded' in f_text.lower():
                style = 'hooded'
            else:
                style = 'non-hooded'
            return style

        if dict_feat['category'] == 'coats':
            if 'single-breasted' in f_text.lower() and 'trench' in f_text.lower():
                style = 'single-breasted-trench'

            if 'double-breasted' in f_text.lower() and 'trench' in f_text.lower():
                style = 'double-breasted-trench'

            if 'raincoat' in f_text.lower():
                style = 'raincoat'
            if 'duffle' in f_text.lower():
                style = 'duffle'
            if 'cape' in f_text.lower():
                style = 'cape'
            if 'raglan' in f_text.lower():
                style = 'raglan'
            if 'wrap' in f_text.lower():
                style = 'wrap'
            if 'parka' in f_text.lower():
                style = 'parka'

            if 'shearling' in f_text.lower():
                style = 'shearling'
            return style

        if dict_feat['category'] == 'jackets':
            if 'blazer' in f_text.lower():
                style = 'blazer'
            if 'fleece' in f_text.lower():
                style = 'fleece'
            if 'denim' in f_text.lower():
                style = 'denim'
            if 'bomber' in f_text.lower():
                style = 'bomber'
            if 'hoodie' in f_text.lower():
                style = 'hoodie'
            if 'biker' in f_text.lower():
                style = 'rider'
            if 'military' in f_text.lower():
                style = 'military'

            if 'sport' in f_text.lower():
                style = 'sports'
            return style

        if dict_feat['category'] == 'dresses':
            if 'empire' in f_text.lower():
                style = 'empire'
            if 'flared' in f_text.lower():
                style = 'flared'
            if 'a-line' in f_text.lower():
                style = 'a-line'
            if 'shift' in f_text.lower():
                style = 'shift'
            if 'bodycon' in f_text.lower():
                style = 'bodycon'
            if 'wrap' in f_text.lower():
                style = 'wrap'
            if 'shirt' in f_text.lower():
                style = 'shirt'

            if 'yoke' in f_text.lower():
                style = 'yoke'
            if 'tunic' in f_text.lower():
                style = 'tunic'
            if 'bardot' in f_text.lower():
                if style is None:
                    style = 'bardot'

        if dict_feat['category'] == 'trousers':
            if 'straight' in f_text.lower() or 'straight leg' in f_text.lower() or 'straight-leg' in f_text.lower():
                style = 'straight'

            if 'slim fit' in f_text.lower() or 'slim-fit' in f_text.lower() or 'slim' in f_text.lower():
                style = 'slim-fit'

            if 'bootcut' in f_text.lower():
                style = 'bootcut'

            if 'wide-leg' in f_text.lower() or 'wide leg' in f_text.lower():
                style = 'wide-leg'

            if 'ultra-wide-leg' in f_text.lower() or 'ultra wide leg' in f_text.lower() \
                    or 'ultra wide' in f_text.lower() or 'ultra-wide' in f_text.lower():

                style = 'wide-leg'

        if dict_feat['category'] == 'jeans':

            if 'skinny' in f_text.lower():
                style = 'skinny'

            if 'bootcut' in f_text.lower():
                style = 'bootcut'

            if 'boyfriend' in f_text.lower():
                style = 'boyfriend'

            if 'loose' in f_text.lower() and 'jean' in f_text:
                style = 'loose'
            if 'moom' in f_text.lower():
                style = 'moom'
            if 'regular' in f_text.lower():
                if 'regular' in f_text.lower() and 'jeans' in f_text.lower() or 'jns' in f_text.lower():
                    style = 'regular'
                else:
                    style = 'regular'

            if 'jegging' in f_text.lower():
                style = 'jegging'

        if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses' \
                or dict_feat['category'] == 'shirts':

            if 'batwing' in f_text.lower():
                style = 'batwing'

            elif 'loose-top' in f_text.lower() or 'loose' in f_text.lower():
                style = 'loose-top'

            elif 'peplum' in f_text.lower():
                style = 'peplum'

            elif 'poncho' in f_text.lower():
                style = 'poncho'

            elif 'ruffled' in f_text.lower():
                style = 'ruffled'

            elif 'tank' in f_text.lower():
                style = 'tank'

            elif 'tunic' in f_text.lower():
                style = 'tunic'

            elif 'henley' in f_text.lower():
                style = 'henley'
            elif 'comisole' in f_text.lower():
                style = 'comisole'
            elif 'boxy' in f_text.lower():
                style = 'boxy'
            elif 'straight' in f_text.lower() and 'loose' in f_text.lower():
                style = 'loose-straight-top'

        return style

    def cut_from_string(self, f_text, dict_feat):
        """
        This method fetches the cut of the item and returns it
        :param f_text: (str) string from which fetch the cut
        :param dict_feat: (dict) feature dictionary
        :return: (str) cut
        """
        list_words = f_text.split()
        cut = None
        if dict_feat['category'] == 'jeans' or dict_feat['category'] == 'trousers':

            if 'straight' in f_text.lower():
                cut = 'straight'
            elif 'skinny' in f_text.lower():
                cut = 'skinny'
            elif 'bootcut' in f_text.lower():
                cut = 'bootcut'
            elif 'flare' in f_text.lower():
                cut = 'flare'
            elif 'wide-leg' in f_text.lower() or 'wide leg' in f_text.lower():
                cut = 'wide-leg'
            elif 'stirrup' in f_text.lower() or 'stir-up' in f_text.lower():
                cut = 'stirrup'

            elif 'peg' in f_text.lower() or 'pegged' in f_text.lower():
                cut = 'pegged'

            elif 'cargo' in f_text.lower():
                cut = 'cargo'

            elif 'palazzo' in f_text.lower():
                cut = 'palazzo'
            elif 'push-ups' in f_text.lower() or 'push' in f_text.lower():
                cut = 'push-ups'
            return cut

        # if dict_feat['category'] == 'jeans':
        #
        #     # if 'flare' in f_text.lower():
        #     #     if len(list_words) == 1:
        #     #         cut = list_words[0]
        #     #         return cut
        #     #
        #     #     if len(list_words) == 2:
        #     #         cut = list_words[0]
        #     #         return cut
        #
        #     if 'peg' in f_text.lower() or 'pegged' in f_text.lower():
        #         cut = 'pegged'
        #
        #     if 'cargo' in f_text.lower() :
        #         cut = 'cargo'
        #
        #     if 'palazzo' in f_text.lower():
        #         cut = 'palazzo'
        #
        #     if 'wide-leg' in f_text.lower() or 'wide leg' in f_text.lower():
        #         cut = 'wide-leg'
        #     if 'flared' in f_text.lower() or 'flare' in f_text.lower():
        #         cut = 'flared'
        #
        # if dict_feat['category'] == 'trousers':
        #
        #     if 'straight' in f_text.lower() or 'straight leg' in f_text.lower() or 'straight-leg' in f_text.lower():
        #         cut = 'straight'
        #     if 'skinny' in f_text.lower():
        #         cut = 'skinny'
        #     if 'bootcut' in f_text.lower():
        #         cut = 'bootcut'
        #     if 'flared' in f_text.lower() or 'flare' in f_text.lower():
        #         cut = 'flared'
        #     if 'wide-leg' in f_text.lower() or 'wide leg' in f_text.lower():
        #         cut = 'wide-leg'
        #     if 'peg' in f_text.lower() or 'pegged' in f_text.lower():
        #         cut = 'pegged'
        #     if 'cargo' in f_text.lower() :
        #         cut = 'cargo'
        #
        #     if 'palazzo' in f_text.lower():
        #         cut = 'palazzo'
        #     if 'stirrup' in f_text.lower():
        #         print("stir up")
        #         cut='stir-up'

        return cut

    def fit_from_string(self,f_text, dict_feat):
        """
        This method fetches the fitting  of the item and returns it
        :param f_text: (str) string from which fetch the fitting
        :param dict_feat: (dict) feature dictionary
        :return: (str) fit
        """

        list_words = f_text.split()
        fit = None
        if dict_feat['category'] == 'jumpers_cardigans':
            if 'oversized' in f_text.lower():
                fit = 'oversized'
            elif 'fitted' in f_text.lower() or 'fit' in f_text.lower():
                fit = 'fitted'
            elif 'loose' in f_text.lower():
                fit = 'loose'
            return fit

        if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses' \
                or dict_feat['category'] == 'shirts':
            if 'boyfriend' in f_text.lower():
                fit = 'boyfriend'
            elif 'fit' in f_text.lower():
                fit = 'fitted'
            return fit

        return fit

    def features_from_string(self, other_features, dict_feat):
        """
        This method matches the string and returns relevant feature mapping
        :param other_features: selenium ids iter
        :param dict_feat: features dictionary
        :return: dict
        """
        extra = ''
        for ele in other_features:
            f_text = ele.text
            extra = extra + f_text + ','

            f_list = f_text.split()

            print(f'f_list {f_text.lower()}')

            if dict_feat['sleeves'] is None:
                if 'sleeve' in f_text.lower() or 'strap' in f_text.lower():
                    sleeves = self.sleeves_type(f_text, dict_feat)
                    dict_feat['sleeves'] = sleeves

            if dict_feat['neckline'] is None:
                if 'neck' in f_text.lower():
                    neck = self.neck_style(f_text, dict_feat)
                    dict_feat['neckline'] = neck

            if dict_feat['pockets'] is None:
                pocket = self.pockets_style(f_text, dict_feat)
                dict_feat['pockets'] = pocket

            if dict_feat['collar'] is None:
                callor = self.callor_style(f_text, dict_feat)
                dict_feat['collar'] = callor

            if dict_feat['waist'] is None:
                waist = self.waist_from_string(f_text, dict_feat)
                dict_feat['waist'] = waist

            if dict_feat['style'] is None:
                style = self.silhouette_style(f_text, dict_feat)
                dict_feat['style'] = style

            if dict_feat['fit'] is None:
                fit = self.fit_from_string(f_text, dict_feat)
                dict_feat['fit'] = fit

            if dict_feat['length'] is None:
                length = self.length_from_string(f_text, dict_feat)
                dict_feat['length'] = length

            if dict_feat['cut'] is None:
                cut = self.cut_from_string(f_text, dict_feat)
                dict_feat['cut'] = cut

            if len(f_list) == 1:

                for i, w in enumerate(f_list):
                    if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses' \
                            or dict_feat['category'] == 'shirts':
                        if 'fit' in w.lower():
                            print(f'fit: {f_list[i]}')
                            dict_feat['fit'] = f_list[i]

                    if 'cuffs' in w.lower():
                        print(f'cuffs: {f_list[i]}')
                        dict_feat['cuffs'] = f_list[i]

            if len(f_list) > 1:

                for i, w in enumerate(f_list):
                    if dict_feat['category'] != 'jackets':
                        if 'collar' in w.lower():
                            print(f'collar: {f_list[i - 1]}')
                            dict_feat['collar'] = f_list[i - 1]
                        if 'pockets' in w.lower():
                            dict_feat['pockets'] = f_text

                    if 'design' in w.lower():
                        print(f'design : {f_list[i - 1]}')
                        dict_feat['design'] = f_list[i - 1]

                    if 'cuffs' in w.lower():
                        print(f'cuffs: {f_list[i-1]}')
                        dict_feat['cuffs'] = f_list[i - 1]

        if 'sleeves' not in dict_feat.keys():
            dict_feat['sleeves'] = None
        if 'neckline' not in dict_feat.keys():
            dict_feat['neckline'] = None
        if 'style' not in dict_feat.keys():
            dict_feat['style'] = None
        if 'fit' not in dict_feat.keys():
            dict_feat['fit'] = None
        if 'cut' not in dict_feat.keys():
            dict_feat['cut'] = None
        if 'cuffs' not in dict_feat.keys():
            dict_feat['cuffs'] = None
        if 'collar' not in dict_feat.keys():
            dict_feat['collar'] = None
        if 'design' not in dict_feat.keys():
            dict_feat['design'] = None
        if 'pockets' not in dict_feat.keys():
            dict_feat['pockets'] = None
        if 'waist' not in dict_feat.keys():
            dict_feat['waist'] = None
        if extra != '':
            dict_feat['extra'] = extra
        else:
            dict_feat['extra'] = None

        return dict_feat

    def length_from_string(self, length, dict_feat):
        """
        This method gets a string as an input and find the length of the item and return it
        :param length: str
        :param dict_feat: feature dictionary
        :return: str
        """
        l_text = length
        l=None
        if dict_feat['category'] == 'dungarees':
            if 'mini' in l_text.lower() and 'dungare' in l_text.lower():
                l = 'mini'
            elif 'midi' in l_text.lower() and 'dungare' in l_text.lower():
                l = 'midi'
            elif 'knee' in l_text.lower()and 'dungare' in l_text.lower():
                l= 'knee-length'
            elif 'maxi' in l_text.lower() and 'dungare' in l_text.lower():
                l= 'maxi-length'
            return l

        if dict_feat['category'] == 'skirts':
            if 'mini' in l_text.lower() and 'skirt' in l_text.lower():
                l = 'mini'
            elif 'midi' in l_text.lower() and 'skirt' in l_text.lower():
                l = 'midi'
            elif 'knee-length' in l_text.lower():
                l= 'knee-length'

            elif 'ankle-length' in l_text.lower():
                l= 'ankle-length'
            elif 'tennis' in l_text.lower():
                l= 'tennis'

            return l

        if dict_feat['category'] == 'jumpsuits_playsuits':

            # if 'maxi' in l_text.lower() or 'ankle' in l_text.lower() or 'full' in l_text.lower()\
            #         or 'long' in l_text.lower() or 'floor' in l_text.lower():
            #     print("maxi")
            #     l='maxi-length'
            # elif 'midi' in l_text.lower() or 'knee' in l_text.lower() or 'mid' in l_text.lower():
            #     print("midi")
            #     l='midi-length'
            # elif 'mini' in l_text.lower() or 'thigh' in l_text.lower():
            #     print("mini")
            #     l='mini-length'
            # elif 'over' in l_text.lower() or 'knee' in l_text.lower():
            #     print('knee')
            #     l='knee-length'
            return l
        if dict_feat['category'] == 'jumpers_cardigans':
            if 'cropped' in l_text.lower() or 'crop' in l_text.lower():
                l= 'cropped'
            elif 'waist' in l_text.lower():
                print("waist")
                l='waist'
            elif 'high-hip' in l_text.lower() or 'high hip' in l_text.lower() :
                print("high-hip")
                l='high-hip'
            elif l != 'high-hip':
                if 'hip' in l_text.lower():
                    print("hip")
                    l='hip'
            elif 'three-quarter' in l_text.lower() and 'length' in l_text.lower() :
                print("three-quarter ")
                l='three-quarter'
            return l

        if dict_feat['category'] == 'sweatshirts':

            if 'cropped' in l_text.lower():
                l= 'cropped'
            elif 'waist' in l_text.lower():
                print("waist")
                l='waist'
            elif 'high-hip' in l_text.lower() or 'high hip' in l_text.lower() :
                print("high-hip")
                l='high-hip'
            elif l != 'high-hip':
                if 'hip' in l_text.lower():
                    print("hip")
                    l='hip'
            elif 'three-quarter' in l_text.lower() and 'length' in l_text.lower() :
                print("three-quarter ")
                l='three-quarter'
            return l

        if dict_feat['category'] == 'coats':
            if 'knee-length' in l_text.lower():
                l= 'knee-length'
            elif 'midi-length' in l_text.lower() or 'midi length' in l_text.lower():
                print("midi-length")
                l='midi-length'
            elif 'short' in l_text.lower():
                print("short")
                l='short'
            elif 'long-length' in l_text.lower() or 'long length' in l_text.lower():
                print("long-length")
                l='long'
            return l
        # lenght_list = ['plus-size', 'maxi', 'midi', 'mini', 'over the knee']
        if dict_feat['category'] == 'dresses':
            if 'plus-size' in l_text.lower():
                print('length plus-size')
                l = 'plus-size'
            elif 'maxi' in l_text.lower() or 'ankle' in l_text.lower() or 'full' in l_text.lower()\
                    or 'long' in l_text.lower() or 'floor' in l_text.lower():
                print("maxi")
                l='maxi-length'
            elif 'midi' in l_text.lower() or 'knee' in l_text.lower() or 'mid' in l_text.lower():
                print("midi")
                l='midi-length'
            elif 'mini' in l_text.lower() or 'thigh' in l_text.lower():
                print("mini")
                l='mini-length'
            elif 'over' in l_text.lower() or 'knee' in l_text.lower():
                print('knee')
                l='knee-length'
            return l


        if dict_feat['category'] == 'jeans' or dict_feat['category'] == 'trousers':
            if 'stirrup' in l_text.lower():
                print("stirrup")
                l='stirrup'
            elif 'classic' in l_text.lower():
                print("classic")
                l='classic'
            elif 'seven-eighths' in l_text.lower() or 'ankle-length' in l_text.lower() or '7/8' in l_text.lower():
                print("seven-eighths")
                l='seven-eighths'
            elif 'capri' in l_text.lower() or 'cropped' in l_text.lower() or 'crop' in l_text.lower():
                l= 'capri'
            return l

        if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses' \
                or dict_feat['category'] == 'shirts':
            if 'cropped shirt' in l_text.lower() or 'crop shirt' in l_text.lower() or 'cropped' in l_text.lower():
                l= 'cropped'
            elif 'short shirt' in l_text.lower():
                print("short")
                l='short'
            elif 'standard' in l_text.lower():
                print("standard")
                l='standard'
            elif 'long' in l_text.lower() and 'shirt' in l_text.lower() or 'extra-long' in l_text.lower():
                print("vary-long")
                l='very-long'
            return l

        if dict_feat['category'] == 't-shirts':
            if 'cropped' in l_text.lower():
                l= 'cropped'
            elif 'standard' in l_text.lower():
                print("standard")
                l='standard'
            elif 'long length' in l_text.lower() or 'long-length' in l_text.lower() or 'extra-long' in l_text.lower():
                print("long")
                l='long'
            return l

        if dict_feat['category'] == 'jackets':
            if 'cropped' in l_text.lower():
                l= 'cropped'
            elif 'waist' in l_text.lower():
                print("waist")
                l='waist'
            elif 'high-hip' in l_text.lower() or 'high hip' in l_text.lower() :
                print("high-hip")
                l='high-hip'
            elif l != 'high-hip':
                if 'hip' in l_text.lower():
                    print("hip")
                    l='hip'
            elif 'three-quarter' in l_text.lower() and 'length' in l_text.lower() :
                print("three-quarter ")
                l='three-quarter'
            return l
        return l

    def pockets_style(self, pocket_str, dict_feat):
        """
        This method fetches the pocket styles of the item and returns it
        :param pocket_str: (str) string from which fetch the pockets
        :param dict_feat: (dict) feature dictionary
        :return: (str) p
        """
        l_text = pocket_str
        list_words = l_text.split()
        p = None
        if dict_feat['category'] == 'coats':
            if 'pocket' in l_text.lower():
                p = 'pockets'
            else:
                p = 'no-pockets'
            return p

        if dict_feat['category'] == 'jackets':
            if 'flap-pocket' in l_text.lower() or 'flap pocket' in l_text.lower():
                p = 'flap-pocket'
            elif 'front' in l_text.lower() and 'pocket' in l_text.lower():
                p = 'front-pockets'
            elif 'side' in l_text.lower() and 'pocket' in l_text.lower():
                p = 'side-pockets'
            return p

        if dict_feat['category'] == 'jeans' or dict_feat['category'] == 'trousers':
            if 'front' in l_text.lower().strip() and 'pocket' in l_text.lower().strip():
                if 'seamed' in l_text.lower().strip():
                    p = 'front-seamed-pockets'
                elif 'no' in l_text.lower().strip():
                    p = 'no-front-pockets'
                else:
                    p = 'front-pockets'
            if 'back' in l_text.lower().strip() and 'pocket' in l_text.lower().strip():
                p = 'back-pockets'
            if 'no' in l_text.lower().strip() and 'back' in l_text.lower().strip():
                p = 'no-back-pockets'
            elif 'front' in l_text.lower() and 'pocket' in l_text.lower().strip():
                p = 'front-pockets'
            elif 'side' in l_text.lower() and 'pocket' in l_text.lower().strip():
                p = 'side-pockets'
            return p
        return p

    def callor_style(self, callor_str, dict_feat):
        """
        This method fetches the collar styles of the item and returns it
        :param callor_str: (str) string from which fetch the collar
        :param dict_feat: (dict) feature dictionary
        :return: (str) p
        """
        l_text = callor_str

        list_words = l_text.split()
        p = None
        if dict_feat['category'] == 'jumpsuits_playsuits':

            if 'square,' in l_text.lower() and 'neck' in l_text.lower():
                p = 'square-neckline'
            elif 'v-neck' in l_text.lower() or 'v--neck' in l_text.lower():
                p = 'v-neckline'

            elif 'halter' in l_text.lower() and 'neck' in l_text.lower():
                p = 'halter-neckline'

            elif 'sweetheart' in l_text.lower():
                p = 'sweetheart-neckline'

            elif 'turtle' in l_text.lower() and 'neck' in l_text.lower():
                p = 'turtle-neckline'
            elif 'polo' in l_text.lower():
                p = 'polo-neckline'

            elif 'scoop-neck' in l_text.lower() or 'scoop neck' in l_text.lower():
                p = 'scoop-neckline'

            return p

        if dict_feat['category'] == 'coats':
            if 'shawl-lapel' in l_text.lower() or 'shawl lapel' in l_text.lower():
                p = 'shawl-lapel'
            elif 'tuxedo' in l_text.lower():
                p = 'tuxedo'
            elif 'stand-up' in l_text.lower() and 'stand up' in l_text.lower():
                p = 'standup-collar'

            elif 'round-neck' in l_text.lower() or 'round neck' in l_text.lower():
                p = 'round'

            elif 'v-neck' in l_text.lower() or 'v--neck' in l_text.lower():
                p = 'v-sharp'

            elif 'waterfall' in l_text.lower():
                p = 'waterfall'

            elif 'notch' in l_text.lower() and 'lapel' in l_text.lower():
                p = 'standard-lapel'
            return p

        if dict_feat['category'] == 'jackets':
            if 'shawl-lapel' in l_text.lower() or 'shawl lapel' in l_text.lower():
                p = 'shawl-lapel'
            elif 'tuxedo' in l_text.lower():
                p = 'tuxedo'
            elif 'stand-up' in l_text.lower() and 'stand up' in l_text.lower():
                p = 'standup-collar'

            elif 'round-neck' in l_text.lower() or 'round neck' in l_text.lower():
                p = 'round'

            elif 'v-neck' in l_text.lower() or 'v--neck' in l_text.lower():
                p = 'v-sharp'

            elif 'waterfall' in l_text.lower():
                p = 'waterfall'

            elif 'notch' in l_text.lower() and 'lapel' in l_text.lower():
                p = 'standard-lapel'
            return p
        return p

    def waist_from_string(self, waist_str, dict_feat):

        """
        This method fetches the waist of the item and returns it
        :param waist_str: (str) string from which fetch the waist
        :param dict_feat: (dict) feature dictionary
        :return: (str) waist
        """

        l_text = waist_str
        list_words = l_text.split()
        waist = None

        if dict_feat['category'] == 'jeans' or dict_feat['category'] == 'trousers':

            if 'waist' in l_text.lower():

                if len(list_words) == 1:
                    waist = list_words[0]

                elif len(list_words) == 2:
                    waist = list_words[0]
                else:
                    if 'regular' in l_text.lower() and 'waist' in l_text.lower():
                        waist = 'regular-waist'

                    if 'high-waist' in l_text.lower() or 'high waist' in l_text.lower():
                        waist = 'high-waist'

            elif 'high-rise' in l_text.lower() or 'high rise' in l_text.lower() or 'regular rise' in l_text.lower() or 'regular-rise' in l_text.lower():
                waist = 'high-rise'

            elif 'high-waist' in l_text.lower() or 'high waist' in l_text.lower():
                waist = 'high-waist'

            elif 'low-rise' in l_text.lower() or 'low rise' in l_text.lower():
                waist = 'low-rise'

            elif 'mid-rise' in l_text.lower() or 'mid rise' in l_text.lower():
                waist = 'medium-rise'

            elif 'ultra' in l_text.lower() and 'low-rise' in l_text.lower() or 'low rise' in l_text.lower():
                waist = 'ultra-low-rise'

            elif 'ultra' in l_text.lower() and 'high-rise' in l_text.lower() or 'high rise' in l_text.lower():
                waist = 'ultra-high-rise'

        return waist

    def save_all_images(self, dict_feat, driver):

        try:
            ids = WebDriverWait(driver, randint(2, 5)).until(
                EC.presence_of_all_elements_located((By.XPATH, '//div[@class="_4accab"]/div/div/img')))
            print(f'Total links {len(ids)}')

            if dict_feat['category'] == 'tunic' or dict_feat['category'] == 'blouses' \
                    or dict_feat['category'] == 'shirts':
                folder = os.path.join(self.data_path, 'shirts&blouses')
            else:
                folder = os.path.join(self.data_path, dict_feat['category'])

            images_name = ''
            # print(f'iamges_name {images_name}')
            link_ = ''
            for i, element in enumerate(ids):
                image = element.get_attribute('src')

                # image = image_link.split('?$n_240w')[0]
                # image_links.append(image_link)
                ext = image.split('.com')[1]
                ext = '.' + ext.split('.')[1]
                print(f'extion : {ext}')

                try:
                    check_internet()
                    r, e = self.get_response(image)
                    unique_filename = str(uuid.uuid4())


                    with lock:
                        os.makedirs(folder, exist_ok=True)
                        status = save_image(r, folder + '/' + unique_filename + ext)

                    if status == 'done':
                        # link_.append(image)
                        # images_name.append(folder + '/' + unique_filename + ext + '::')

                        if len(ids)-1 == i:
                            images_name =images_name+ folder + '/' + unique_filename + ext
                        else:
                            images_name = images_name + folder + '/' + unique_filename + ext + '::'
                        print(images_name)
                        if len(ids)-1 == i:
                            link_ = link_ + image
                        else:
                            link_ = link_ + image + '::'
                        # print(link_)

                        dict_feat['img_name'] = images_name
                        dict_feat['image'] = link_
                    # else:
                    #     dict_feat['img_name'] = None
                except Exception as e:
                    # dict_feat['img_name'] = None
                    print(e)
            print(link_)
            print(images_name)
            return dict_feat

                # if dict_feat['img_name'] is not None:
                #     dict_feat['img_name'] = images_name
                #     dict_feat['image'] = link_

        except Exception as e:
            print(f'Exception While Saving Images: {e}')
        return dict_feat

    def fetch_detail_from_ad_links(self,driver, link, dict_feat):
        """
        This method finds all the features from the link and returns features into a dictionary
        :param driver: selenium web driver
        :param link: item link
        :param dict_feat: feature dictionary
        :return: dict
        """
        check_internet()
        try:
            driver.get(link)
        except Exception as e:
            driver.quit()
            dict_feat['Error'] = 'error'
            return dict_feat
        time.sleep(randint(2,6))

        try:
            ele = driver.find_element_by_xpath('//meta[@property="og:title"]')
            title = ele.get_attribute('content')
            title = title.text
            len_from_title = self.length_from_string(str(title), dict_feat=dict_feat)
            print(f'length {len_from_title}')
            sleeves = self.sleeves_type(str(title), dict_feat)
            pocket = self.pockets_style(str(title), dict_feat)
            callor = self.callor_style(str(title), dict_feat)
            waist = self.waist_from_string(str(title), dict_feat)
            cut = self.cut_from_string(str(title), dict_feat)
            style = self.silhouette_style(str(title), dict_feat)
            fit = self.fit_from_string(str(title), dict_feat)
            neck = self.neck_style(str(title), dict_feat)
        except Exception as e:
            print("Not Found Length:")
            len_from_title = None
            sleeves = None
            title = None
            style = None
            waist = None
            cut = None
            fit = None
            neck = None
            callor = None
            pocket = None
        time.sleep(randint(2, 5))

        if title is None:
            try:
                title = driver.title

                len_from_title = self.length_from_string(str(title), dict_feat=dict_feat)
                sleeves = self.sleeves_type(str(title), dict_feat)
                pocket = self.pockets_style(str(title), dict_feat)
                callor = self.callor_style(str(title), dict_feat)
                waist = self.waist_from_string(str(title), dict_feat)
                cut = self.cut_from_string(str(title), dict_feat)
                style = self.silhouette_style(str(title))
                fit = self.fit_from_string(str(title), dict_feat)
                neck = self.neck_style(str(title), dict_feat)
            except Exception as e:
                len_from_title = None
                sleeves = None
                style = None
                waist = None
                cut = None
                fit = None
                neck = None
                pocket = None
                callor = None

        dict_feat['title'] = title
        dict_feat['length'] = len_from_title
        dict_feat['sleeves'] = sleeves
        dict_feat['style'] = style
        dict_feat['waist'] = waist
        dict_feat['cut'] = cut
        dict_feat['fit'] = fit
        dict_feat['neckline'] = neck
        dict_feat['pockets'] = pocket
        dict_feat['collar'] = callor

        # try:
        #     ele = driver.find_element_by_xpath('//img[@data-test="imagery-img1"]')
        #     image = ele.get_attribute('src')
        #     try:
        #         check_internet()
        #         r, e = self.get_response(image)
        #         if r != '':
        #
        #             unique_filename = str(uuid.uuid4())
        #             folder = os.path.join(self.data_path, dict_feat['category'])
        #             with lock:
        #                 os.makedirs(folder, exist_ok=True)
        #                 status = save_image(r, folder+'/'+unique_filename + self.ext)
        #             if status == 'done':
        #                 dict_feat['img_name'] = folder+'/'+unique_filename + self.ext
        #             else:
        #                 dict_feat['img_name'] = None
        #         else:
        #             self.not_fetch(image+''+dict_feat['url'])
        #
        #     except Exception as e:
        #         dict_feat['img_name'] = None
        #         print(e)
        # except Exception as e:
        #     print("Not Found Image:")
        #     image = None
        # dict_feat['image'] = image
        dict_feat = self.save_all_images(dict_feat, driver)
        try:
            ele = driver.find_element_by_xpath('//meta[@itemprop="color"]')
            color = ele.get_attribute('content')
            print(color)
        except Exception as e:
            print("Not Found Length:")
            color = None
        dict_feat['color'] = color

        time.sleep(randint(1, 3))

        try:
            other_features = WebDriverWait(driver, randint(0, 2)).until(
                EC.presence_of_all_elements_located((By.XPATH, '//h4[contains(text(), "Highlights")]/parent::div/ul/li')))
            print(f'other Features: {len(other_features)}')

            dict_feat = self.features_from_string(other_features, dict_feat)
        except Exception as e:
            dict_feat['Error'] = 'error'
            print("exception: during fetching Feature: ", str(e))

        return dict_feat

    def get_response(self, url):
        """
        To return response of a certain Url
        Args:
            url (str): Url to get data from

        Returns:
            r (Request Object): response of get request
            e (str): exception if any
        """
        try:
            jar = cookiejar.CookieJar()
            r = requests.get(
                url,
                verify=False,
                stream=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_1)"
                                  + " AppleWebKit/537.36"
                                  + " (KHTML, like Gecko) Chrome/39.0.2171.95 Safari/537.36"
                },
                cookies=jar,
                timeout=20
            )
            # r.raise_for_status()
            # if r.status_code == 200:
            #     print('Success!')
            # else:
            #     r = ""
            return r, ""
        except Exception as e:
            print("An exception occurs in get_response! %s", e)
            return "", e

    def __call__(self):

        if self.mode == 'links':
            driver = lunch_webdriver(url='https://www.google.com/', headless=True)
            time.sleep(randint(10, 30))
            try:
                driver = self.fetch_links_from_all_next_pages(driver=driver, url=self.url, category=self.cat)
            except Exception as e:
                time.sleep(randint(20, 60))

            driver.quit()

        if self.mode == 'details':

            # link = 'https://www.farfetch.com/uk/shopping/women/oscar-de-la-renta-floral-embroidered-midi-dress-item-16970906.aspx?storeid=11092'
            # cat='shirts'
            # dict_feat = {'category': cat, 'url': link}
            # dict_feat = self.fetch_detail_from_ad_links(driver=self.driver, link=link, dict_feat=dict_feat)
            # print(dict_feat)
            # exit()
            # print(self.mode)
            if not self.r_queue.empty():

                for i in range(self.r_queue.qsize()):

                    if self.r_queue.qsize() == 0:
                        self.driver.quit()
                        return 'reload_webdriver'

                    link = self.r_queue.get()
                    link = link.decode("utf-8")
                    link, cat = self.sep_info_from_link(url=link)

                    dict_feat = {'category': cat, 'url': link}

                    try:
                        dict_feat = self.fetch_detail_from_ad_links(driver=self.driver, link=link, dict_feat=dict_feat)
                    except Exception as e:
                        print(e)
                        time.sleep(randint(30, 60))
                    self.driver.delete_all_cookies()
                    if dict_feat['img_name'] is not None or 'Error' not in dict_feat.keys():
                        print(len(list(dict_feat.keys())))
                        print(dict_feat)
                        s = json.dumps(dict_feat)
                        self.dict_queue.put(s)
                    else:
                        self.not_fetch.put(link)
                        continue
            else:
                print(" Queue is empty")
                self.driver.quit()
                return



