import time
import configparser
import ast
import re
import math
import uuid
import json

import pandas as pd
from random import randint
from utils import lunch_webdriver, save_image
from redis_queue import RedisQueue
from internet_connection import check_internet
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

import requests

import http.cookiejar as cookiejar


class FetchImagesLinks:

    def __init__(self, mode, website_name, r_queue, dict_queue=None, cat=None, url=None):
        self.mode = mode

        if 'links' in self.mode:
            print("links")
            self.website_name = website_name
            config = configparser.ConfigParser(interpolation=None)
            config.read('configs/config.ini')
            self.cat = cat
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

            self.ext = ast.literal_eval(config.get(self.website_name, "ext"))
            print(self.ext)

            print(self.data_path)
            self.dict_queue = dict_queue

        self.r_queue=r_queue
        self.not_fetch = RedisQueue('not_fetch_ad_links')

    def scroll_down(self, driver):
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

    def total_images_available(self, driver):
        total_add_xpath = '//p[contains(text(),"styles found")]'
        try:
            styles = WebDriverWait(driver, randint(0, 2)).until(
                EC.presence_of_element_located((By.XPATH, total_add_xpath)))

            styles = styles.text
            total_styles = re.findall(r"[0-9,]+", styles)
            total_styles = re.sub("[^\d\.]", "", total_styles[0])  # remove comma
            total_styles = int(total_styles)
        except Exception as e:
            print("exception: during fetching Styles: ", e)
            total_styles = 0
        return total_styles

    def total_pages_available(self, total_styles):
        total_pages = 1
        if total_styles > self.images_per_page+10:
            total_pages = math.ceil(total_styles / int(self.images_per_page))

            return total_pages
        else:
            return total_pages

    def sep_info_from_link(self, url):
        cat = url.split('::')[0]
        # filter = url.split('::')[1]
        # label = url.split('::')[2]
        url = url.split('::')[1]
        return url, cat

    def fetch_links(self, driver):

        links = []
        # driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        driver = self.scroll_down(driver)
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
        this method go through all the next pages and fetch the links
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

        total_styles = self.total_images_available(driver)
        print(f'Total : {total_styles}')
        time.sleep(randint(2, 10))
        number_of_pages = self.total_pages_available(total_styles)
        print(f'Number Of Pages : {number_of_pages}')

        while not completed:
            check_internet()
            try:

                links = self.fetch_links(driver)
                print("Length of links: ", len(links))
                for i in range(len(links)):
                    link = category+'::'+links[i]
                    self.r_queue.put(link)
                # print(links)
                # data_frame = data_frame.append(links, ignore_index=True)
                # print(f'dataframe.shape :{data_frame.shape}')

                page += 1

                if page >= number_of_pages:
                # if page==2:
                    completed = True
                    # return data_frame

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
                print("refresh the driver")

        # driver.quit()
        print("Done")
        return driver

    def features_from_string(self, other_features, dict_feat):

        for ele in other_features:
            f_text = ele.text
            # print(f'f_text: {f_text}')
            f_list = f_text.split()
            # print(f'f_list {f_list}')

            if len(f_list) == 1:

                for i, w in enumerate(f_list):
                    if dict_feat['category'] == 'dresses':
                        if 'sleeves' in w.lower() or 'sleeve' in w.lower():
                            if 'quarter' in w.lower():
                                print(f' Quarter: {f_list[i:]}')
                                dict_feat['sleeves']= f_list[i:]
                        # else:
                        #     print(f'Sleeves: {f_list[i]}')
                            break

                        elif 'strap' in w.lower():
                            print(f'strap: {f_list[i]}')
                            dict_feat['sleeves'] = f_list[i]
                    # else:
                    #     print(f'Sleeveless')

                        if 'neck' in w.lower():

                            print(f'neck: {f_list[i]}')
                            dict_feat['neckline'] = f_list[i]

                    if 'style' in w.lower():
                        print(f'style: {f_list[i]}')
                        dict_feat['style'] = f_list[i]
                    if 'fit' in w.lower():
                        print(f'fit: {f_list[i]}')
                        dict_feat['fit'] = f_list[i]

                    if 'cut' in w.lower():
                        print(f'cut: {f_list[i]}')
                        dict_feat['cut'] = f_list[i]
                    if 'cuffs' in w.lower():
                        print(f'cuffs: {f_list[i]}')
                        dict_feat['cuffs'] = f_list[i]
                    if 'waist' in w.lower():
                        dict_feat['waist'] = f_list[i]
                    if 'rise' in w.lower():
                            dict_feat['waist'] = f_list[i]

            if len(f_list) > 1:

                for i, w in enumerate(f_list):

                    if dict_feat['category'] == 'dresses':

                        if 'sleeves' in w.lower():
                            if 'quarter' in w.lower():
                                print(f' Quarter: {f_list[i-1:]}')
                                dict_feat['sleeves'] = f_list[i-1]
                            else:
                                print(f'Sleeves: {f_list[i-1]}')
                                dict_feat['sleeves'] = f_list[i - 1]
                            continue

                        if 'strap' in w.lower():
                            print(f'strap: {f_list[i]}')
                            dict_feat['sleeves'] = f_list[i]

                        if 'neck' in w.lower():
                            print(f'neck: {f_list[i-1]}')
                            dict_feat['neckline'] = f_list[i - 1]

                        if 'collar' in w.lower():
                            print(f'collar: {f_list[i - 1]}')
                            dict_feat['collar'] = f_list[i - 1]

                        if 'design' in w.lower():
                            if f_list[i - 1].lower() == 'strapless':
                                print('sleeves : SleevesLess')
                                dict_feat['sleeves'] = 'strapless'
                                # print('Strapless')
                            else:
                                print(f'design : {f_list[i - 1]}')
                                dict_feat['design'] = f_list[i - 1]

                    if 'style' in w.lower():
                        print(f'style: {f_list[i-1]}')
                        dict_feat['style'] = f_list[i - 1]

                    if 'fit' in w.lower():
                        if len(f_list) <= 3:
                            print(f'fit: {f_list[i-1]}')
                            dict_feat['fit'] = f_list[i - 1]

                    if 'cut' in w.lower():
                        print(f'cut: {f_list[i-1]}')
                        dict_feat['cut'] = f_list[i - 1]

                    if 'cuffs' in w.lower():
                        print(f'cuffs: {f_list[i-1]}')
                        dict_feat['cuffs'] = f_list[i - 1]

                    if 'front' in w.lower():
                        print(f'front :{f_list[i -1]} ')
                        dict_feat['style'] = f_list[i - 1]

                    if 'yoke' in w.lower():
                        print(f'style :{f_list[i -1]} ')
                        dict_feat['style'] = f_list[i - 1]
                    if 'pockets' in w.lower():
                        dict_feat['pockets'] = f_list[i - 1]
                    if 'waist' in w.lower():
                        if len(f_list)<= 3:
                            dict_feat['waist'] = f_list[i - 1]
                    if 'rise' in w.lower():
                        if len(f_list) <= 3:
                            dict_feat['waist'] = f_list[i - 1]

                    # if 'hem' in w.lower():
                    #     dict_feat['pockets'] = f_list[i - 1]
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
        # if 'rise' not in dict_feat.keys():
        #     dict_feat['rise'] = None
        return dict_feat

    def length_from_string(self, length, dict_feat):
        l_text = length
        print(f'llllllllll: {l_text}')
        print(l_text.split())
        l=None
        # lenght_list = ['plus-size', 'maxi', 'midi', 'mini', 'over the knee']
        if dict_feat['category'] == 'dresses':
            if 'plus-size' in l_text.lower():
                print('length plus-size')
                l = 'plus-size'
            if 'maxi' in l_text.lower():
                print("maxi")
                l='maxi'
            if 'midi' in l_text.lower():
                print("midi")
                l='midi'
            if 'mini' in l_text.lower():
                print("mini")
                l='mini'
            if 'over' in l_text.lower() or 'knee' in l_text.lower():
                print('knee')
                l='knee'
        if dict_feat['category'] == 'jeans':
            if 'stirrup' in l_text.lower():
                print("stirrup")
                l='stirrup'
            if 'classic' in l_text.lower():
                print("classic")
                l='classic'
            if 'seven-eighths' in l_text.lower():
                print("seven-eighths")
                l='seven-eighths'
        return l

    def fetch_detail_from_ad_links(self,driver, link, dict_feat):

        # dict_feat = {'url': link}
        check_internet()
        try:
            driver.get(link)
        except Exception as e:
            driver.quit()
            dict_feat['Error'] = 'error'
            return dict_feat
        time.sleep(randint(2,6))
        try:
            pop = WebDriverWait(driver, randint(2, 5)).until(
            EC.presence_of_element_located((By.XPATH, '//a[contains(text(), "SHOW MORE")]')))
            pop.click()
            print("click on Show More")
        except Exception as e:
            print("Not click on Show More")
        time.sleep(2)
        try:
            ele = driver.find_element_by_xpath('//meta[@property="og:title"]')
            title = ele.get_attribute('content')
            title = title.text
            len_from_title = self.length_from_string(str(title), dict_feat=dict_feat)
        except Exception as e:
            print("Not Found Length:")
            len_from_title = None
            title = None
        time.sleep(randint(2, 5))
        if title is None:
            try:
                title = driver.title

                len_from_title = self.length_from_string(str(title), dict_feat=dict_feat)
            except Exception as e:
                len_from_title = None

        dict_feat['title'] = title
        dict_feat['length'] = len_from_title

        try:
            ele = driver.find_element_by_xpath('//meta[@property="og:image"]')
            image = ele.get_attribute('content')
            try:
                check_internet()
                r, e = self.get_response(image)
                unique_filename = str(uuid.uuid4())
                status = save_image(r, self.path+unique_filename + self.ext)
                if status == 'done':
                    dict_feat['img_name'] = unique_filename
                else:
                    dict_feat['img_name'] = None
            except Exception as e:
                dict_feat['img_name'] = None
                print(e)
        except Exception as e:
            print("Not Found Image:")
            image = None
        dict_feat['image'] = image

        try:
            color = WebDriverWait(driver, randint(0, 2)).until(
                EC.presence_of_element_located((By.XPATH, '//label[contains(text(), "COLOUR")]/following-sibling::span')))
            color = color.text
        except Exception as e:
            print("exception: during fetching title: ", str(e))
            color = None
        dict_feat['color'] = color

        try:
            other_features = WebDriverWait(driver, randint(0, 2)).until(
                EC.presence_of_all_elements_located((By.XPATH, '//div[@class="product-description"]/ul/li')))
            print(f'other Features: {len(other_features)}')
            dict_feat = self.features_from_string(other_features, dict_feat)
        except Exception as e:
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
        # print("get_response")
        # print("url: ", url)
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

    def save_info(self, dict_feat):

        data_frame = pd.DataFrame(columns=list(dict_feat.keys()))
        # data_frame.columns = field_names
        data_frame = data_frame.append(dict_feat, ignore_index=True)
        path = 'image_data/'
        file_name = 'asos.csv'
        save_path = path + file_name

        data_frame.to_csv(save_path, mode='a', header=False)
        del data_frame

    def __call__(self):

        # driver = lunch_webdriver(url='https://www.google.com/')
        data = pd.DataFrame()
        # ext = '.png'
        if self.mode == 'links':
            driver = lunch_webdriver(url='https://www.google.com/', headless=True)
            time.sleep(randint(10, 30))
            try:
                driver = self.fetch_links_from_all_next_pages(driver=driver, url=self.url, category=self.cat)
            except Exception as e:
                time.sleep(randint(20, 60))

            driver.quit()

        if self.mode == 'details':

            print(self.mode)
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
                        # print(dict_feat)
                    except Exception as e:
                        print(e)
                        time.sleep(randint(30, 60))
                        # continue

                    if dict_feat['img_name'] is not None or 'Error' not in dict_feat.keys():
                        print(len(list(dict_feat.keys())))
                        print(dict_feat)
                        s = json.dumps(dict_feat)
                        self.dict_queue.put(s)
                    else:
                        self.not_fetch.put(link)
                        continue
                    try:

                        self.save_info(dict_feat=dict_feat)
                    except Exception as e:
                        print(e)
            else:
                print(" Queue is empty")
                self.driver.quit()
                return


