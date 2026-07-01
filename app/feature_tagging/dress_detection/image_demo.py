import torch
import os
import cv2
from yolo.utils.utils import *
from predictors.YOLOv3 import YOLOv3Predictor
import glob
from tqdm import tqdm
import sys
import json
from helpers.ImageLoader import load_images_from_folder


device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
torch.cuda.empty_cache()

model_dir = '/content/drive/MyDrive/Clothes Detection Models/yolo models/'
#YOLO PARAMS
yolo_df2_params = {   "model_def" : model_dir+"yolov3-df2.cfg",
"weights_path" : model_dir+"yolov3-df2_15000.weights",
"class_path": model_dir+"df2.names",
"conf_thres" : 0.5,
"nms_thres" :0.6,
"img_size" : 416,
"device" : device}



#DATASET
dataset = 'df2'

yolo_params = yolo_df2_params

#Classes
classes = load_classes(yolo_params["class_path"])

detectron = YOLOv3Predictor(params=yolo_params)


path = '/content/pictures'
images, filenames = load_images_from_folder(path)

detections = []

keypoints_dic = {}

for i in range (len(images)):
    detections.append(detectron.get_detections(images[i]))

    img_dic = {}
    img_keypoints = []
    img_labels = []
    
    for x1, y1, x2, y2, cls_conf, cls_pred in detections[i]:
        
        # if(classes[int(cls_pred)]=="short sleeve top" or classes[int(cls_pred)]=="long sleeve top"):
        print ('cls_pred ',cls_pred)
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        y1 = 0 if y1<0 else y1
        
        new_img = images[i][y1:y2,x1-5:x2+20]

        points = inference.Predict_keypoints(new_img, int(cls_pred))

        img_keypoints.append(points)
        img_labels.append(int(cls_pred))

        ## save image
        #
        # name = '.'.join(filenames[i].split('.')[:-1])
        #
        # if(new_img.any()):  
        #     print ('saving')  
        #     cv2.imwrite('Crops2/'+'crop_'+name+'_'+str(int(cls_pred))+'.jpg', new_img)         
        #     img_id = path.split('/')[-1].split('.')[0]

    img_dic['labels'] = img_labels
    img_dic['keypoints'] = img_keypoints

    keypoints_dic[filenames[i]] = [img_dic]

with open("keypoints.json", "w") as outfile:
    json.dump(keypoints_dic, outfile)

print('Images Successfully Cropped and Saved')
