import json
import numpy as np
import cv2
import os
from tqdm import tqdm


# from feature_tagging.dress_detection.dress_detect import detectron
# from feature_tagging.dress_detection.helpers.ImageLoader import load_images_from_folder
from feature_tagging.keypoints_detection.tools import inference
from feature_tagging.training_pipeline import person_detect

cwd = os.getcwd()
os.chdir(cwd + '/feature_tagging/KGDet/mmdetection')
from feature_tagging.KGDet.mmdetection.inference import get_detections
os.chdir(cwd)

model_pth = 'saved_models/Keypoints Detection Models/pose_hrnet-w48_384x288-deepfashion2_mAP_0.7017.pth'

gt_class_keypoints_dict = {1: (0, 25), 2: (25, 58), 3: (58, 89),
            4: (89, 128), 5: (128, 143), 6: (143, 158), 7: (158, 168),
            8: (168, 182), 9: (182, 190), 10: (190, 219),
            11: (219, 256), 12: (256, 275), 13: (275, 294)}

def load_images_from_folder(folder):
    images = []
    filenames = []
    for filename in os.listdir(folder):
        img = cv2.imread(os.path.join(folder,filename))
        if img is not None:
            images.append(img)
            filenames.append(filename)
    return images, filenames

def return_img_with_keypoints(image, filename):
    """
    takes image and their names, detects dress, finds key points, resizes keypoints with reference to
    the size of original images and return image with keypoints.

    Args:
        image: list containing images(RGB)
        filenames: list containing names of images
    """

    # detections = []

    images = [image]

    keypoints_dic = {}

    for i in range(len(images)):

        detections = []

        person_det_flag = 0
        print ('\nreading image ',filename[i])

        # detect person in front
        bbox = person_detect.detect_persons(images[i])

        if bbox:
            person_det_flag = 1
            crop_person_img = images[i][bbox[1]:bbox[3],bbox[0]:bbox[2]]

            crop_person_img = cv2.cvtColor(crop_person_img, cv2.COLOR_BGR2RGB)
            detections.append(get_detections(crop_person_img))
        else:
            detections.append(get_detections(images[i]))

        img_dic = {}
        img_keypoints = []
        img_labels = []

        image2 = images[i].copy()

        for x1, y1, x2, y2, cls_conf, cls_pred in detections[0]:
            cls_pred = cls_pred + 1 # in our dictionary, predicted class starts from 1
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

            if (person_det_flag == 1):
                y1, y2, x1, x2 = y1+bbox[1], y2+bbox[1], x1+bbox[0], x2+bbox[0]

            new_img = images[i][y1:y2, x1:x2]

            points, confidence = inference.Predict_keypoints(new_img, int(cls_pred), model_pth, show_frame=0)

            for j in range(len(points)):

                points[j][0] = points[j][0] + x1
                points[j][1] = points[j][1] + y1

            img_keypoints.append(points)
            img_labels.append(int(cls_pred))

            ## show image
            # image2 = images[i].copy()
            for j in range(len(points)):

                conf = confidence[j]

                x = points[j][0]
                y = points[j][1]

                floor, ceil = gt_class_keypoints_dict[int(cls_pred)] # return tuple

                if (j >= floor) and (j <= ceil):

                    if (conf>0.1):

                        print (j)

                        image2 = cv2.circle(image2, (x, y), radius=3, color=(0, 0, 255), thickness=-1)


            # if(new_img.any()):
            #     print ('saving')
            #
            #     # cv2.imwrite(out_path+'/'+name+'_'+str(int(cls_pred))+'.png', image2)

        return image2


def save_keypoints(images, filenames, out_path):
    """
    takes images and their names, detects dress, finds key points, resizes keypoints with reference to
    the size of original images and save them in a json file.

    Args:
        images: list containing images(RGB)
        filenames: list containing names of images
    """

    # detections = []

    keypoints_dic = {}

    for i in range(len(images)):

        detections = []

        person_det_flag = 0
        print ('\nreading image ',filenames[i])

        # detect person in front
        bbox = person_detect.detect_persons(images[i])

        import matplotlib.pyplot as plt
        plt.imshow(images[i])
        plt.show()

        cwd = os.getcwd()
        os.chdir(cwd + '/feature_tagging/KGDet/mmdetection')

        if bbox:

            bbox[1] = int(bbox[1])
            bbox[3] = int(bbox[3])
            bbox[0] = int(bbox[0])
            bbox[2] = int(bbox[2])

            print ('bbox' ,bbox)
            person_det_flag = 1
            crop_person_img = images[i][bbox[1]:bbox[3],bbox[0]:bbox[2]]

            plt.imshow(crop_person_img)
            plt.show()
            crop_person_img = cv2.cvtColor(crop_person_img, cv2.COLOR_BGR2RGB)
            detections.append(get_detections(crop_person_img))
        else:
            image_rgb = cv2.cvtColor(images[i], cv2.COLOR_BGR2RGB)
            detections.append(get_detections(image_rgb))

        os.chdir(cwd)


        img_dic = {}
        img_keypoints = []
        img_labels = []

        print (' detections[0] ', detections)

        for x1, y1, x2, y2, cls_conf, cls_pred in detections[0]:
            cls_pred = cls_pred + 1 # in our dictionary, predicted class starts from 1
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

            if (person_det_flag == 1):
                y1, y2, x1, x2 = y1+bbox[1], y2+bbox[1], x1+bbox[0], x2+bbox[0]

            new_img = images[i][y1:y2, x1:x2]

            points, confidence = inference.Predict_keypoints(new_img, int(cls_pred), model_pth, show_frame=0)

            for j in range(len(points)):

                points[j][0] = points[j][0] + x1
                points[j][1] = points[j][1] + y1

            img_keypoints.append(points)
            img_labels.append(int(cls_pred))

            ## show image
            image2 = images[i].copy()
            for j in range(len(points)):

                conf = confidence[j]

                x = points[j][0]
                y = points[j][1]

                floor, ceil = gt_class_keypoints_dict[int(cls_pred)] # return tuple

                if (j >= floor) and (j <= ceil):

                    if (conf>0.1):

                        print (j)

                        image2 = cv2.circle(image2, (x, y), radius=3, color=(0, 0, 255), thickness=-1)

            # cv2.imshow('image window', image2)
            # # add wait key. window waits until user presses a key
            # cv2.waitKey(0)
            # # and finally destroy/close all open windows
            # cv2.destroyAllWindows()

            # save image
            os.makedirs(out_path, exist_ok=True)
            name = '.'.join(filenames[i].split('.')[:-1])
            if(new_img.any()):
                print ('saving')

                cv2.imwrite(out_path+'/'+name+'_'+str(int(cls_pred))+'.png', image2)
                img_id = path.split('/')[-1].split('.')[0]


    #     img_dic['labels'] = img_labels
    #     img_dic['keypoints'] = img_keypoints
    #
    #     keypoints_dic[filenames[i]] = [img_dic]
    #
    # with open("keypoints.json", "w") as outfile:
    #     json.dump(keypoints_dic, outfile)

    print('Images Successfully Cropped and Saved')


if __name__ == '__main__':

    ext = ['png', 'jpg', 'jpeg', 'webp']

    # path = '/home/revolveai/REVOLVEAI_PROJECTS/test_imgs'
    # path = '/home/revolveai/REVOLVEAI_PROJECTS/test_sample'

    path = '/home/revolveai/ahsan/REVOLVEAI_PROJECTS/data2/tesst_sample/test_sample'
    out_path = '/home/revolveai/ahsan/REVOLVEAI_PROJECTS/data2/output6'

    sub_files = os.listdir(path)

    if (sub_files[0].split('.')[-1] in ext):

        images, filenames = load_images_from_folder(path)
        save_keypoints(images, filenames, out_path)

    else:

        for i in tqdm(range(len(sub_files))):

            sub_file = sub_files[i]
            sub_path = path+'/'+sub_file

            images, filenames = load_images_from_folder(sub_path)

            sub_out_path = out_path+'/'+sub_file
            save_keypoints(images, filenames, sub_out_path)
