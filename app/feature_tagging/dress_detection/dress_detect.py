import torch

from feature_tagging.dress_detection.yolo.utils.utils import load_classes
from feature_tagging.dress_detection.predictors.YOLOv3 import YOLOv3Predictor

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
torch.cuda.empty_cache()

# dress detection model directory
model_dir = 'saved_models/Clothes Detection Models/yolo models/'

# YOLO PARAMS
yolo_df2_params = {   "model_def" : model_dir+"yolov3-df2.cfg",
"weights_path" : model_dir+"yolov3-df2_15000.weights",
"class_path": model_dir+"df2.names",
"conf_thres" : 0.5,
"nms_thres" :0.6,
"img_size" : 416,
"device" : device}

# dress detection model params
yolo_params = yolo_df2_params

# Classes to detect from image
classes = load_classes(yolo_params["class_path"])

# load dress detection model
detectron = YOLOv3Predictor(params=yolo_params)