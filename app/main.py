import json
import numpy as np
import cv2

from feature_tagging.dress_detection.dress_detect import detectron
from feature_tagging.dress_detection.helpers.ImageLoader import load_images_from_folder
from feature_tagging.keypoints_detection.tools import inference

model_pth = 'saved_models/Keypoints Detection Models/pose_hrnet-w48_384x288-deepfashion2_mAP_0.7017.pth'
path = '/home/ahsan/Downloads/images'

images, filenames = load_images_from_folder(path)

def show_keypoints(image):
    """
    takes images, detects dress, finds key points, resizes key-points with reference to
    the size of original images. draws key-points on the images and returns images.

    Args:
        image: images(RGB)
    Returns:
        Image: image with drawn key-points.
    """

    detec = detectron.get_detections(image)

    img_keypoints = []
    img_labels = []

    for x1, y1, x2, y2, cls_conf, cls_pred in detec:
        cls_pred = cls_pred + 1 # in our dictionary, predicted class starts from 1
        # if(classes[int(cls_pred)]=="short sleeve top" or classes[int(cls_pred)]=="long sleeve top"):
        print('predicted class ', cls_pred)
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        y1 = 0 if y1 < 0 else y1

        if (x1-5) < 0:
            x1=0
        else:
            x1=x1 - 5

        if (x2+20) > np.shape(image)[1]:
            x2 = np.shape(image)[1]
        else:
            x2=x2+20

        new_img = image[y1:y2, x1:x2]

        points = inference.Predict_keypoints(new_img, int(cls_pred), model_pth, show_frame=0)

        for j in range(len(points)):
            points[j][0] = points[j][0] + x1
            points[j][1] = points[j][1] + y1

        img_keypoints.append(points)
        img_labels.append(int(cls_pred))

        ## show image
        for j in range(len(points)):
            x = points[j][0]
            y = points[j][1]

            image = cv2.circle(image, (x, y), radius=3, color=(0, 0, 255), thickness=-1)

    return image


def save_keypoints(images, filenames):
    """
    takes images and their names, detects dress, finds key points, resizes keypoints with reference to
    the size of original images and save them in a json file.

    Args:
        images: list containing images(RGB)
        filenames: list containing names of images
    """

    detections = []

    keypoints_dic = {}

    for i in range(len(images)):

        print ('\nreading image ',filenames[i])

        detections.append(detectron.get_detections(images[i]))

        img_dic = {}
        img_keypoints = []
        img_labels = []

        for x1, y1, x2, y2, cls_conf, cls_pred in detections[i]:
            cls_pred = cls_pred + 1 # in our dictionary, predicted class starts from 1
            # if(classes[int(cls_pred)]=="short sleeve top" or classes[int(cls_pred)]=="long sleeve top"):
            print('predicted class ', cls_pred)
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            y1 = 0 if y1 < 0 else y1

            if (x1-5) < 0:
                x1=0
            else:
                x1=x1 - 5

            if (x2+20) > np.shape(images[i])[1]:
                x2 = np.shape(images[i])[1]
            else:
                x2=x2+20

            new_img = images[i][y1:y2, x1:x2]

            points = inference.Predict_keypoints(new_img, int(cls_pred), model_pth, show_frame=0)

            for j in range(len(points)):
                points[j][0] = points[j][0] + x1
                points[j][1] = points[j][1] + y1

            img_keypoints.append(points)
            img_labels.append(int(cls_pred))

            ## show image
            image2 = images[i].copy()
            for j in range(len(points)):
                x = points[j][0]
                y = points[j][1]

                image2 = cv2.circle(image2, (x, y), radius=3, color=(0, 0, 255), thickness=-1)

            cv2.imshow('image window', image2)
            # add wait key. window waits until user presses a key
            cv2.waitKey(0)
            # and finally destroy/close all open windows
            cv2.destroyAllWindows()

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


if __name__ == '__main__':
    save_keypoints(images, filenames)
