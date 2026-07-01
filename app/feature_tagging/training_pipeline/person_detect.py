import cv2
import numpy as np

from feature_tagging.person_detection.Efficient_det import efficient_det

# efficient detector labels
efficient_dict = {
  0: "person"
}

def increase_bbox_size(bbox, img_h, img_w, thresh=0.02):
    """
    increases bbox size of the dress

    Args:
        bbox: bbox cordinates
        img_h: image height
        img_w: image width
        thresh: ratio with which bbox size will increase

    returns:
        x1, y1, x2, y2: increased bbox cordinates
    """

    x1, y1, x2, y2 = bbox

    x1 = round(x1 * (1 - thresh))
    y1 = round(y1 * (1 - thresh))
    x2 = round(x2 * (1 + thresh))
    y2 = round(y2 * (1 + thresh))
    if (x1 < 0):
        x1 = 0
    if (y1 < 0):
        y1 = 0
    if (x2 > img_w):
        x2 = img_w
    if (y2 > img_h):
        y2 = img_h
    return [x1, y1, x2, y2]

def select_biggest_bbox(eff_bbox):

    if (len(eff_bbox) == 1):
        return eff_bbox[0]

    heights = []
    for i in range(len(eff_bbox)):
        height = eff_bbox[i][3] - eff_bbox[i][1]
        heights.append(height)

    idx = np.argmax(heights)
    return eff_bbox[idx]


def detect_persons(frame):
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    img_h = frame.shape[0]
    img_w = frame.shape[1]

    print (img_h, img_w)

    preds = efficient_det.Efficient_Det(frame)

    print ('#################  preds',preds)

    if (len(preds) > 0):

        eff_bbox = []
        i = 0
        for j in range(len(preds[i]['rois'])):
            x1, y1, x2, y2 = preds[i]['rois'][j].astype(np.int)
            obj = preds[i]['class_ids'][j]
            score = float(preds[i]['scores'][j])

            if obj in efficient_dict:
                eff_bbox.append([x1, y1, x2, y2])

        print('#################  eff_bbox', eff_bbox)

        if (len(eff_bbox) > 0):
            bbox = select_biggest_bbox(eff_bbox)
            bbox = increase_bbox_size(bbox, img_h, img_w)
            return bbox
        else:
            return None
    else:
        return None


