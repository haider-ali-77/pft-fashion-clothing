import numpy as np
import os
import pandas as pd
import configparser
import json
from tqdm import tqdm
import cv2

from feature_tagging.dress_detection.dress_detect import detectron
from feature_tagging.dress_detection.helpers.ImageLoader import load_images_from_folder
from feature_tagging.training_pipeline import person_detect
from feature_tagging.keypoints_detection.tools import inference


pft_config = configparser.ConfigParser()
pft_config.read('configs/CONFIG.INI')

classes_id_names ={1:'short sleeve top',
2:'long sleeve top',
3:'short sleeve outwear',
4:'long sleeve outwear',
5:'vest',
6:'sling',
7:'shorts',
8:'trousers',
9:'skirt',
10:'short sleeve dress',
11:'long sleeve dress',
12:'vest dress',
13:'sling dress'}

gt_class_keypoints_dict = {1: (0, 25), 2: (25, 58), 3: (58, 89),
            4: (89, 128), 5: (128, 143), 6: (143, 158), 7: (158, 168),
            8: (168, 182), 9: (182, 190), 10: (190, 219),
            11: (219, 256), 12: (256, 275), 13: (275, 294)}

model_pth = 'saved_models/Keypoints Detection Models/pose_hrnet-w48_384x288-deepfashion2_mAP_0.7017.pth'


def save_keypoints(data_pth, keypoints_class):
    # images, filenames = load_images_from_folder(data_pth)

    keypoints_dict = {}

    ##
    all_files = os.listdir(data_pth)
    step = 1000
    for i in tqdm(range(0, len(all_files), step)):
        selected_files = all_files[i:i+step]

        images = []
        filenames = []
        for filename in selected_files:
            img = cv2.imread(os.path.join(data_pth,filename))
            if img is not None:
                images.append(img)
                filenames.append(filename)


        detections = []
        for i in tqdm(range(len(images))):

            person_det_flag = 0
            print('\nreading image ', filenames[i])

            # detect person in front
            bbox = person_detect.detect_persons(images[i])

            if bbox:
                person_det_flag = 1
                crop_person_img = images[i][bbox[1]:bbox[3], bbox[0]:bbox[2]]
                detections.append(detectron.get_detections(crop_person_img))
            else:
                detections.append(detectron.get_detections(images[i]))

            detections[i] = inference.relevent_cls_bbox(detections[i], keypoints_class)


            for x1, y1, x2, y2, cls_conf, cls_pred in detections[i]:
                cls_pred = cls_pred + 1  # in our dictionary, predicted class starts from 1
                print('predicted class ', cls_pred)
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                y1 = 0 if y1 < 0 else y1

                if (x1 - 5) < 0:
                    x1 = 0
                else:
                    x1 = x1 - 5

                if (x2 + 20) > np.shape(images[i])[1]:
                    x2 = np.shape(images[i])[1]
                else:
                    x2 = x2 + 20

                if (person_det_flag == 1):
                    y1, y2, x1, x2 = y1 + bbox[1], y2 + bbox[1], x1 + bbox[0], x2 + bbox[0]

                new_img = images[i][y1:y2, x1:x2]

                points, confidence = inference.Predict_keypoints(new_img, int(cls_pred), model_pth, show_frame=0)

                for j in range(len(points)):
                    points[j][0] = points[j][0] + x1
                    points[j][1] = points[j][1] + y1

                cls_pred_name = classes_id_names[cls_pred]

                sub_key_dict = {}
                sub_key_dict['class'] = cls_pred_name
                sub_key_dict['keypoints'] = points
                sub_key_dict['conf'] = confidence
                keypoints_dict[filenames[i]] = sub_key_dict


    with open("temperory_files/"+keypoints_class+"_keypoints.json", "w") as outfile:
        json.dump(keypoints_dict, outfile)

    print('Images Successfully Cropped and Saved')