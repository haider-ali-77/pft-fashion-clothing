from fastapi import APIRouter, File, UploadFile
import os

dress_keypoints_router = APIRouter()

@dress_keypoints_router.post("/dress_keypoints")
async def get_dress_keypoints(file: UploadFile = File(...)):
    """
        takes an images, detects the dress and its keypoints, predicts features
        using keypoints and returns the garment_category, display_name, predicted_features.
    Args:
        file: image
    Returns:
        dict: dictionary containing garment_category, display_name, predicted_features of the dress.
    """
    print ('running')
    file_path, file_extension = os.path.splitext(file.filename)
    file_name = file_path.split("/")[-1]

    image = await file.read()  # <-- image

    # # keypoints detection from image
    # garment_category, display_name, keypoints = keypoints_detection_model(image)
    # # Predict features from keypoints
    # predicted_features = features_prediction(garment_category= garment_category, display_name=display_name, keypoints=keypoints)
    # response = features

    dummy_response = {'garment_category': 'Dress',
                      'display_name': ['Sleeves', 'Neckline', 'Length', 'style'],
                      'predicted_features': ['sleeveless', 'v-neckline', 'mini-length', 'a-line'],
                      }
    response = dummy_response
    return response