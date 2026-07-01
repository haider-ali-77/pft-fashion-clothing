from feature_tagging.scrapper.farfetch import FarFetch
from feature_tagging.scrapper.utils import sep_info_from_link
import configparser
import ast
from feature_tagging.scrapper.redis_queue import RedisQueue

config = configparser.ConfigParser(interpolation=None)
config.read('configs/config.ini')

r_queue = RedisQueue('farfetch_ad_links')

dict_queue = RedisQueue("farfetch_dict_feat")

urls = ast.literal_eval(config.get('farfetch', "urls"))
for url in urls:
    url, cat = sep_info_from_link(url=url)
    print(f'{cat}: {url}')

    farfetch = FarFetch(mode='links', website_name='farfetch', r_queue=r_queue, cat=cat, url=url)
    farfetch()
    del farfetch

# fetch_images_links = FarFetch(mode='details', website_name='farfetch', r_queue=r_queue, dict_queue=dict_queue)
# fetch_images_links()
