from feature_tagging.scrapper.asos import FetchImagesLinks
from feature_tagging.scrapper.farfetch import FarFetch
import concurrent.futures
import time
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
    '''
    if input string is "links" this method execute links fetch pipline
    if input string is "details" this method execute the detail fetch pipeline


    :param task: string e.g  tasks = ['fetch_links', 'fetch_details']
    :return:process id
    '''

    config = configparser.ConfigParser(interpolation=None)
    config.read('configs/config.ini')
    r_queue = RedisQueue('farfetch_ad_links')

    dict_queue = RedisQueue("farfetch_dict_feat")

    urls = ast.literal_eval(config.get('farfetch', "urls"))
    print(urls)

    print(len(urls))
    if 'links' in task:
        for url in urls:

            url, cat = sep_info_from_link(url=url)
            print(f'{cat}: {url}')

            farfetch = FarFetch(mode='links', website_name='farfetch', r_queue=r_queue, cat=cat, url=url)
            farfetch()
            del farfetch

    if 'details' in task:

        while True:
            try:
                check_queue('farfetch_ad_links')
                farfetch = FarFetch(mode='details', website_name='farfetch', r_queue=r_queue, dict_queue=dict_queue)
                farfetch()
                del farfetch
                time.sleep(300)
            except Exception as e:
                del farfetch
                time.sleep(300)


def main():
    # tasks = ['links']
    tasks = ['links', 'details', 'details','details', 'details', 'details', 'details', 'details', 'details']
    max_worker = len(tasks)
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=max_worker) as executor:
        for task in tasks:
            results.append(executor.submit(run, task))
        for future in concurrent.futures.as_completed(results):
            try:
                data = future.result()
            except Exception as exc:
                pass
    print("killed process whole_program")
    time.sleep(20)


if __name__ == '__main__':
    time.sleep(5)
    main()

