from feature_tagging.scrapper.asos import FetchImagesLinks
import concurrent.futures
import time
import os
import redis
from feature_tagging.scrapper.redis_queue import RedisQueue
from feature_tagging.scrapper.utils import sep_info_from_link
import configparser
import ast


def redis_queue_check(queue_name: str) -> bool:
    '''
    this check Redis queue is empty or not

    :param queue_name: name of the which is checked
    :return:True if queue is not empty else False if queue is empty
    '''
    _queue = RedisQueue(queue_name)
    if _queue.empty():
        return False
    else:
        print(queue_name + " queue is Not Empty")
        return True


def check_queue(queue_name: str):
    '''
    this method call the redis_queue_check method every minute
    :param queue_name:
    :return:
    '''

    while not redis_queue_check(queue_name):
        print(queue_name + " queue is empty")
        time.sleep(60)


def run(task: str):
    """
    if input string is "links" this method execute links fetch pipline
    if input string is "details" this method execute the detail fetch pipeline


    :param task: string e.g  tasks = ['links', 'details']
    """
    print("run")

    time.sleep(3)
    config = configparser.ConfigParser(interpolation=None)
    config.read('configs/config.ini')
    r_queue = RedisQueue('asos_ad_links')

    dict_queue = RedisQueue("farfetch_dict_feat")
    print("run")
    urls = ast.literal_eval(config.get('asos', "urls"))
    print(urls)

    print(len(urls))
    if 'links' in task:
        for url in urls:

            url, cat = sep_info_from_link(url=url)
            print(f'{cat}: {url}')

            fetch_images_links = FetchImagesLinks(mode='links', website_name='asos', r_queue=r_queue, cat=cat, url=url)
            fetch_images_links()
            del fetch_images_links

    if 'details' in task:
        print("details")

        while True:
            try:
                check_queue('asos_ad_links')
                fetch_images_links = FetchImagesLinks(mode='details', website_name='asos', r_queue=r_queue, dict_queue=dict_queue)
                fetch_images_links()
                del fetch_images_links
                time.sleep(300)
            except Exception as e:
                del fetch_images_links
                time.sleep(300)


def main():

    tasks = ['links', 'details', 'details','details', 'details', 'details']
    # tasks = ['links']
    max_worker = len(tasks)
    print(max_worker)
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=max_worker) as executor:
        for task in tasks:
            time.sleep(1)
            results.append(executor.submit(run, task))
        for future in concurrent.futures.as_completed(results):
            try:
                data = future.result()
            except Exception as exc:
                pass
    print("killed process whole_program")
    time.sleep(20)


if __name__ == '__main__':
    # time.sleep(5)
    main()


