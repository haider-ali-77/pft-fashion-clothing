import configparser
from tqdm import tqdm
from feature_tagging.training_pipeline.save_keypoints import save_keypoints


pft_config = configparser.ConfigParser()
pft_config.read('configs/CONFIG.INI')

# target_tops = ['Dress', 'Jackets', 'Coats', 'Jumpers_cardigans', 'Jumpsuits_playsuits',
#                    'Shirts_tunics', 'Sweatshirts', 'T-shirts', 'Dungarees', 'Skirts',
#                    'Trousers', 'Shorts', 'Jeans']
target_tops = ['Dress', 'Jackets', 'Coats', 'Jumpers_cardigans', 'Jumpsuits_playsuits',
                   'Shirts_tunics', 'Sweatshirts', 'T-shirts', 'Dungarees', 'Skirts',
                   'Trousers', 'Shorts']

data_pth = ["/media/med360_ssd2/pft_data/data/dresses",
            "/media/med360_ssd2/pft_data/data/jackets",
            "/media/med360_ssd2/pft_data/data/coats",
            "/media/med360_ssd2/pft_data/data/jumpers_cardigans",
            "/media/med360_ssd2/pft_data/data/jumpsuits_playsuits",
            "/media/med360_ssd2/pft_data/data/shirts&blouses",
            "/media/med360_ssd2/pft_data/data/sweatshirts",
            "/media/med360_ssd2/pft_data/data/t-shirts",
            "/media/med360_ssd2/pft_data/data/dungarees",
            "/media/med360_ssd2/pft_data/data/skirts",
            "/media/med360_ssd2/pft_data/data/trousers",
            "/media/med360_ssd2/pft_data/data/shorts",
            ]

for i in tqdm(range(len(target_tops))):
    save_keypoints(data_pth[i], target_tops[i])