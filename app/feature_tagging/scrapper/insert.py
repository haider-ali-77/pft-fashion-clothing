
from redis_queue import RedisQueue
import json
import time
import ast
import pandas as pd
# Import DictWriter class from CSV module
from csv import DictWriter

# data = "{\"category\": \"dresses\", \"url\": \"https://www.asos.com/asos-maternity/asos-design-maternity-velvet-cowl-neck-pencil-midi-dress-in-berry/prd/201203089?colourWayId=201203100&cid=8799\", \"title\": \"ASOS DESIGN maternity velvet cowl neck pencil midi dress in berry | ASOS\", \"length\": \"midi\", \"img_name\": \"886dd301-432d-4a1a-9265-1d6c64104bd4\", \"image\": \"https://images.asos-media.com/products/asos-design-maternity-velvet-cowl-neck-pencil-midi-dress-in-berry/201203089-1-berry\", \"color\": \"BERRY\", \"neckline\": \"Cowl\", \"fit\": \"to\", \"design\": \"baby\", \"sleeves\": null, \"style\": null, \"cut\": null, \"cuffs\": null, \"collar\": null}"
# data = json.loads(data)
# print(type(data))
# df = pd.DataFrame(columns=list(data.keys()))
#
# df = df.append(data, ignore_index=True)
#
# d2 = "{\"category\": \"dresses\", \"url\": \"https://www.asos.com/miss-selfridge/miss-selfridge-cord-shirt-dress-in-blush/prd/201112192?colourWayId=201112203&cid=8799\", \"title\": \"Miss Selfridge cord shirt dress in blush | ASOS\", \"length\": null, \"img_name\": \"3546a996-bfcd-488c-b700-ee57cd4151f8\", \"image\": \"https://images.asos-media.com/products/miss-selfridge-cord-shirt-dress-in-blush/201112192-1-blush\", \"color\": \"Blush\", \"collar\": \"Spread\", \"fit\": \"Regular\", \"sleeves\": null, \"neckline\": null, \"style\": null, \"cut\": null, \"cuffs\": null, \"design\": null}"
# dat = json.loads(d2)
#
# df = df.append(dat, ignore_index=True)
# print(df)
#

def insert_dict_into_df(q_name):
    """
    get the dict_feat from redis queue (dict_feat queue)
    and insert dict_feat into database
    :return: bool
    """

    try:
        dict_feat_queue = RedisQueue(q_name)

        while not dict_feat_queue.empty():
            dict = dict_feat_queue.get()
            dict_feat = json.loads(dict)
            # field_names = list(dict_feat.keys())
            print(dict_feat)
            data_frame = pd.DataFrame(columns=list(dict_feat.keys()))
            # data_frame.columns = field_names
            data_frame = data_frame.append(dict_feat, ignore_index=True)
            path = 'image_data/'
            file_name ='asos.csv'
            save_path = path+file_name

            data_frame.to_csv(save_path, mode='a', header=False)
            del data_frame
            # # Open your CSV file in append mode
            # # Create a file object for this file
            # path = 'image_data/'
            # file_name =field_names[0]+'.csv'
            # save_path = path+file_name
            #
            # with open(save_path, 'a') as f_object:
            #     # Pass the file object and a list
            #     # of column names to DictWriter()
            #     # You will get a object of DictWriter
            #     dictwriter_object = DictWriter(f_object, fieldnames=field_names)
            #
            #     # Pass the dictionary as an argument to the Writerow()
            #     dictwriter_object.writerow(dict_feat)
            #     print(f'{dict_feat}')
            #
            #     # Close the file object
            #     f_object.close()

    except Exception as e:
        print("Redis queue is not connected")
        #time.sleep(2)
        return False


def check_dict_feat():
    """
    call method insert_dict_into_db
    :return:
    """
    q_name = 'asos_dict_feat'
    # dict_feat_queue = RedisQueue(q_name)
    # data = dict_feat_queue.get()
    # data_dict = json.loads(data)
    #
    # data_frame = pd.DataFrame(columns=list(data_dict.keys()))
    # data_frame = data_frame.append(data_dict, ignore_index=True)

    while not insert_dict_into_df(q_name):
        print("")
        time.sleep(5)


check_dict_feat()