from __future__ import absolute_import
from __future__ import division
from __future__ import print_function

import argparse
import os
import pprint

import torch
import torch.nn.parallel
import torch.backends.cudnn as cudnn
import torch.optim
import torch.utils.data
import torch.utils.data.distributed
import torchvision.transforms as transforms

import cv2
import numpy as np
import math

import configparser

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


from feature_tagging.keypoints_detection.lib.config import cfg
from feature_tagging.keypoints_detection.lib.config import update_config
from feature_tagging.keypoints_detection.lib.core.inference import get_final_preds
from feature_tagging.keypoints_detection.lib import models


def parse_args():
    parser = argparse.ArgumentParser(description='Train keypoints network')
    # general
    parser.add_argument('--cfg',
                        help='experiment configure file name',
                        type=str,
                        default='feature_tagging/keypoints_detection/experiments/deepfashion2/hrnet/w48_384x288_adam_lr1e-3.yaml')

    parser.add_argument('opts',
                        help="Modify config options using the command-line",
                        default=None,
                        nargs=argparse.REMAINDER,
                        )

    parser.add_argument('--modelDir',
                        help='model directory',
                        type=str,
                        default='')
    parser.add_argument('--logDir',
                        help='log directory',
                        type=str,
                        default='')
    parser.add_argument('--dataDir',
                        help='data directory',
                        type=str,
                        default='')
    parser.add_argument('--prevModelDir',
                        help='prev Model directory',
                        type=str,
                        default='')
    parser.add_argument('--image',
                        help='image path',
                        type=str,
                        default='')

    args = parser.parse_args()
    return args

# efficient detector labels
efficient_dict = {
  0: "person"
}

def image_resize_aspect(img, newWidth ):
    """
    resize an image by maintaining the aspect ratio

    Args:
        img: image in RGB
        newWidth: dimension in which we have to resize image

    Returns:
        resized image
    """

    old_size = img.shape  #(h,w,3)
    desired_size  = newWidth
    
    if (old_size[0] < desired_size and old_size[1] < desired_size):

        new_im = np.zeros([desired_size,desired_size,3])
        y = (desired_size-old_size[0])//2
        x = (desired_size-old_size[1])//2
        new_im[y:y+old_size[0],x:x+old_size[1]] = img
    
    else:
        ratio = float(desired_size)/max(old_size)
        new_size = tuple([int(x*ratio) for x in old_size])

        new_size = (new_size[1], new_size[0]) # (w,h)
        img = cv2.resize(img, (new_size)) # new_size = (width, height)

        new_im = np.zeros([desired_size,desired_size,3])
        y = (desired_size-new_size[1])//2
        x = (desired_size-new_size[0])//2

        # print (x, y)
        new_im[y:y+new_size[1],x:x+new_size[0]] = img

    return np.uint8(new_im)


def get_max_preds(batch_heatmaps):
    '''
    get predictions from score maps

    Args:
        heatmaps: numpy.ndarray([batch_size, num_joints, height, width])

    Returns:
        preds: predicted krypoints
        maxvals: confidence of predicted keypoints

    '''
    assert isinstance(batch_heatmaps, np.ndarray), \
        'batch_heatmaps should be numpy.ndarray'
    assert batch_heatmaps.ndim == 4, 'batch_images should be 4-ndim'

    batch_size = batch_heatmaps.shape[0]
    num_joints = batch_heatmaps.shape[1]
    width = batch_heatmaps.shape[3]
    heatmaps_reshaped = batch_heatmaps.reshape((batch_size, num_joints, -1))
    idx = np.argmax(heatmaps_reshaped, 2)
    maxvals = np.amax(heatmaps_reshaped, 2)

    maxvals = maxvals.reshape((batch_size, num_joints, 1))
    idx = idx.reshape((batch_size, num_joints, 1))

    preds = np.tile(idx, (1, 1, 2)).astype(np.float32)

    preds[:, :, 0] = (preds[:, :, 0]) % width
    preds[:, :, 1] = np.floor((preds[:, :, 1]) / width)

    pred_mask = np.tile(np.greater(maxvals, 0.0), (1, 1, 2))
    pred_mask = pred_mask.astype(np.float32)

    preds *= pred_mask
    return preds, maxvals


def get_final_preds(config, output):
    """
    takes output of the model and the config file, does post processing on keypoints,
    returns predicted keypoints and their confidence.

    Args:
        config: model config file
        output: output of keypoints model

    return:
        preds: list containing predicted 294 keypoints.
        maxvals: list containing confidence of predicted keypoints.
    """
    heatmap_height = config.MODEL.HEATMAP_SIZE[1]
    heatmap_width = config.MODEL.HEATMAP_SIZE[0]

    if config.MODEL.TARGET_TYPE == 'gaussian':
        batch_heatmaps = output
        coords, maxvals = get_max_preds(batch_heatmaps)
        # post-processing
        if config.TEST.POST_PROCESS:
            for n in range(coords.shape[0]):
                for p in range(coords.shape[1]):
                    hm = batch_heatmaps[n][p]
                    px = int(math.floor(coords[n][p][0] + 0.5))
                    py = int(math.floor(coords[n][p][1] + 0.5))
                    if 1 < px < heatmap_width-1 and 1 < py < heatmap_height-1:
                        diff = np.array(
                            [
                                hm[py][px+1] - hm[py][px-1],
                                hm[py+1][px]-hm[py-1][px]
                            ]
                        )
                        coords[n][p] += np.sign(diff) * .25

    elif config.MODEL.TARGET_TYPE == 'coordinate':
        coords= output
        batch_size, num_kpoints, _ = coords.shape

        idx = np.round(coords.reshape(-1, 2)).astype(np.int)
        coord_heatmaps = coord_heatmaps.reshape(-1, heatmap_height, heatmap_width)
        maxvals = []
        for i, heatmap in enumerate(coord_heatmaps):
            maxvals.append(heatmap[idx[i][1], idx[i][0]])

        maxvals = np.array(maxvals).reshape(batch_size, num_kpoints, 1)
            
    preds = coords.copy()

    return preds, maxvals


def Inference_on_img(image, key, img_name, out_dir):
    """
    takes an image, detects and crops dress, predicts dress type,
    predicts key-points, draws key-points on image, and saves image.
    Args:
        image: rgb image
        key: predicted dress type
        img_name: image name
        out_dir: directory where image will be saved
    """
    args = parse_args()
    update_config(cfg, args)

    image = image_resize_aspect(image, 256)

    if torch.cuda.is_available():
        device = torch.device("cuda:0")
        batch_size = cfg.TEST.BATCH_SIZE_PER_GPU * torch.cuda.device_count()

    # cudnn related setting
    cudnn.benchmark = cfg.CUDNN.BENCHMARK
    torch.backends.cudnn.deterministic = cfg.CUDNN.DETERMINISTIC
    torch.backends.cudnn.enabled = cfg.CUDNN.ENABLED

    model = eval('models.' + cfg.MODEL.NAME + '.get_pose_net')(
        cfg, is_train=False
    )

    if cfg.TEST.MODEL_FILE:
        model.load_state_dict(torch.load(cfg.TEST.MODEL_FILE), strict=True)  # False
    else:
        print ('no model found')

    model = model.cuda()
    model.eval()

    normalize = transforms.Normalize(
        mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
    )
    transform = transforms.Compose([
        transforms.ToTensor(),
        normalize,
    ])

    tfn_image = transform(image)
    tfn_image_tnsr = torch.FloatTensor(tfn_image)
    tfn_image_tnsr = tfn_image_tnsr.unsqueeze(0).cuda()
    output = model(tfn_image_tnsr)
    preds, maxvals = get_final_preds(cfg, output.detach().cpu().numpy())

    floor = gt_class_keypoints_dict[key][0]
    ceil = gt_class_keypoints_dict[key][1]

    for i in range(len(preds[0])):

        if (i >= floor) and (i < ceil):
            x = round((preds[0][i][0]) * 4)
            y = round((preds[0][i][1]) * 4)

            if (maxvals[0][i][0] > 0.1):
                image = cv2.circle(image, (x,y), radius=3, color=(0, 0, 255), thickness=-1)

    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    cv2.imwrite(out_dir+'/'+img_name,image)


def resize_keypoints(key_points, old_size, new_size):
    """
    takes predicted key-points, original image size of dress, resized image size of dress
    for which key-points are predicted, resizes key-points w.r.t the original image.

    Args:
        key_points: predicted key-points
        old_size: original image size of dress
        new_size: resized image size of dress

    returns:
        key_points: resized key-points
    """

    Ry=old_size[0]/new_size[0]
    Rx=old_size[1]/new_size[1]

    for i in range(len(key_points[0])):

        key_points[0][i][0] = key_points[0][i][0] * Rx
        key_points[0][i][1] = key_points[0][i][1] * Ry

    return key_points


def Predict_keypoints(image, key, model_pth, show_frame=0):
    """
    takes image of dress, dress class, model path and returns predicted key-points

    Args:
        image: cropped image of dress.
        key: predicted type of dress.
        model_pth: key-points model path
        show_frame= boolean var, to show image with predicted key-points.
    returns:
        points: key-points of dress
    """
    args = parse_args()
    update_config(cfg, args)

    old_shape = image.shape
    # # aspect ratio
    # image = image_resize_aspect(image, 256)
    # no acpect ration
    image_resize = cv2.resize(image,(288,384))
    new_shape = image_resize.shape

    if torch.cuda.is_available():
        device = torch.device("cuda:0")
        batch_size = cfg.TEST.BATCH_SIZE_PER_GPU * torch.cuda.device_count()

    # cudnn related setting
    cudnn.benchmark = cfg.CUDNN.BENCHMARK
    torch.backends.cudnn.deterministic = cfg.CUDNN.DETERMINISTIC
    torch.backends.cudnn.enabled = cfg.CUDNN.ENABLED

    model = eval('models.' + cfg.MODEL.NAME + '.get_pose_net')(
        cfg, is_train=False
    )

    if cfg.TEST.MODEL_FILE:
        model.load_state_dict(torch.load(cfg.TEST.MODEL_FILE), strict=True)  # False
    else:
        print ('no model found')
        model.load_state_dict(torch.load(model_pth))

    model = model.cuda()
    model.eval()

    normalize = transforms.Normalize(
        mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
    )
    transform = transforms.Compose([
        transforms.ToTensor(),
        normalize,
    ])

    tfn_image = transform(image_resize)
    tfn_image_tnsr = torch.FloatTensor(tfn_image)
    tfn_image_tnsr = tfn_image_tnsr.unsqueeze(0).cuda()
    output = model(tfn_image_tnsr)
    preds, maxvals = get_final_preds(cfg, output.detach().cpu().numpy())

    # print ('#############')
    # print (np.shape(preds))
    # print (np.shape(maxvals))

    floor = gt_class_keypoints_dict[key][0]
    ceil = gt_class_keypoints_dict[key][1]

    # resize keypoints
    preds = resize_keypoints(preds, old_shape, new_shape)

    # extract keypoints for predicted class
    points = []
    confidence = []
    for i in range(len(preds[0])):
        # if (i >= floor) and (i < ceil):
        x = int(round((preds[0][i][0]) * 4))
        y = int(round((preds[0][i][1]) * 4))
        points.append([x,y])
        confidence.append(maxvals[0][i][0])

        print (np.shape(image),x,y)

        # image = cv2.circle(image, (x, y), radius=3, color=(0, 0, 255), thickness=-1)

    if (show_frame == 1):
        cv2.imshow('image window', image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
            
    return points, confidence


def increase_bbox_size(x1, y1, x2, y2, img_h, img_w, thresh=0.1):
    """
    increases bbox size of the dress

    Args:
        x1, y1, x2, y2: bbox cordinates
        img_h: image height
        img_w: image width
        thresh: ratio with which bbox size will increase

    returns:
        x1, y1, x2, y2: increased bbox cordinates
    """
    
    x1 = x1 * (1-thresh)
    y1 = y1 * (1-thresh)
    x2 = x2 * (1+thresh)
    y2 = y2 * (1+thresh)
    if (x1 < 0):
        x1 = 0
    if (y1 < 0):
	    y1 = 0
    if (x2 > img_w):
        x2 = img_w
    if (y2 > img_h):
	    y2 = img_h
    return x1, y1, x2, y2

def relevent_cls_bbox(detection, clothing_class):

    target_tops = ['Dress', 'Jackets', 'Coats', 'Jumpers_cardigans', 'Jumpsuits_playsuits',
                   'Shirts_tunics', 'Sweatshirts', 'T-shirts', 'Dungarees']
    target_bottoms = ['Trousers', 'Jeans', 'Shorts', 'Skirts']

    tops = ['short sleeve top', 'long sleeve top', 'short sleeve outwear', 'long sleeve outwear',
            'vest', 'sling', 'short sleeve dress', 'long sleeve dress', 'vest dress', 'sling dress']
    bottoms = ['shorts', 'trousers', 'skirt']

    idx = 0
    for x1, y1, x2, y2, cls_conf, cls_pred in detection:
        cls_pred = int(cls_pred) + 1  # in our dictionary, predicted class starts from 1

        pred_class = classes_id_names[cls_pred]
        print (pred_class)

        if (pred_class in tops) and (clothing_class in target_tops):
            return [detection[idx]]
        if (pred_class in bottoms) and (clothing_class in target_bottoms):
            return [detection[idx]]

        idx = idx + 1

    return []






# if __name__ == '__main__':

#     img_dir = ''
#     out_dir = ''
#     names = os.listdir(img_dir)

#     for i in range(len(names)):
        
#         img_name = names[i]
#         path = img_dir+'/'+img_name
#         image = cv2.imread(path)
#         image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
#         name = path.split('.')[:-1]
#         name = '.'.join(name)
#         key = int(name.split('_')[-1])
#         Inference_on_img(image, key, img_name, out_dir)