from feature_tagging.KGDet.mmdetection.mmdet.apis import init_detector, inference_detector, show_result

# config_file = '../configs/faster_rcnn_r50_fpn_1x.py'
config_file= '../configs/kgdet_moment_r50_fpn_1x-demo.py'
# checkpoint_file = '../checkpoints/faster_rcnn_r50_fpn_1x_20181010-3d1b3351.pth'
checkpoint_file = '../checkpoints/KGDet_epoch-12.pth'

# build the model from a config file and a checkpoint file
model = init_detector(config_file, checkpoint_file, device='cuda:0')

def get_detections(img):

    # test a single image and show the results
    # img = '/home/revolveai/projects/KGDet/data/demo_dataset/image/002092.jpg'  # or img = mmcv.imread(img), which will only load it once
    result = inference_detector(model, img)
    bboxes = show_result(img, result, model.CLASSES)

    return bboxes