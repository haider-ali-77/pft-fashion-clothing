import redis
import configparser
import ast


class RedisQueue(object):
    """Simple Queue with Redis Backend"""
    def __init__(self, name, namespace='sets', **redis_kwargs):

       #config = configparser.ConfigParser()
       #config.read('../data/config.ini')
       #self.host = config.get("Redis", "host")
       #self.password = config.get("Redis", "password")
       #self.port = config.get("Redis", "port")

        # """The default connection parameters are: host='localhost', port=6379, db=0"""

       self.__db = redis.Redis(**redis_kwargs)
       self.key = '%s:%s' %(namespace, name)

    def qsize(self):
        """Return the approximate size of the queue."""
        # return self.__db.lset(self.key)
        return self.__db.scard(self.key)

        # return self.__db.llen(self.key) # for list

    def empty(self):
        """Return True if the queue is empty, False otherwise."""
        return self.qsize() == 0

    def put(self, item):
        """Put item into the queue."""
        # self.__db.rpush(self.key, item) # for list
        try:
            self.__db.sadd(self.key, item) # for sets
        except AssertionError as er:
            print(f'Error {er}')

    def scan_match(self, match_str):
        # sscan sets: search_queue 0 match * 1283769775 * COUNT 31000
        match_str = str('*'+match_str+'*')

        item = self.__db.sscan(name=self.key, cursor=0, match=match_str, count=self.qsize())


        # if item:
        #     print(item[1])
        # else:
        #     print("not found", item[1])

        return item[1]

    def remove_(self, itm):
        print(self.key)
        res = self.__db.srem(self.key, itm)
        return res

    def get(self):
        """Remove and return an item from the queue.

        If optional args block is true and timeout is None (the default), block
        if necessary until an item is available."""
        item = self.__db.spop(self.key, 1)
        # if block:
        #     item = self.__db.blpop(self.key, timeout=timeout)
        #     # item = self.__db.spop(self.key)
        # else:
        #     item = self.__db.lpop(self.key)

        if item:
            item = item[0]
        return item

    def get_nowait(self):
        """Equivalent to get(False)."""
        return self.get(False)


#q = RedisQueue('carsales_ad_links')
# # q.put('umer')
# if not q.empty():
#     for _ in range(q.qsize()):
#         print(q.qsize())
#print(q.get())
# else:
#     print("carsales is empty")

# import json
# q = RedisQueue('asos_dict_feat_v2 ')
# q2 = RedisQueue('farfetch_dict_feat_dresses_jeans')
#
# asos_dict_list = []
#
# q_size = q.qsize()
# print(q_size)
# exit()
#
# for _ in range(q_size):
#     dict = q.get()
#     dict_ = json.loads(dict)
#     asos_dict_list.append(dict_)
#     q2.put(dict)
#
# asos_data_dict = {}
# asos_data_dict['data'] = asos_dict_list
#
# file = '/home/ahsan/pft/app/pft_data/farfetch/dresses_jeans.json'
# with open(file, 'w', encoding='utf8') as json_file:
#     json.dump(asos_data_dict, json_file, ensure_ascii=False)