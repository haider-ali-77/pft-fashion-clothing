from fastapi import APIRouter, File, UploadFile
import os
import io
import cv2
from starlette.responses import StreamingResponse

from save_imgs_with_keypoints import return_img_with_keypoints

keypoints_test_router = APIRouter()

@keypoints_test_router.post("/test_keypoints")
async def test_dress_keypoints(file: UploadFile = File(...)):
    """
        takes  images, detects the dress and its keypoints, return images with keypoints.
    Args:
        file: images zip
    Returns:
        file: images with keypoints zip
    """

    print ('image received')

    extensions = ['png', 'jpg', 'jpeg', 'webp']

    # files = file.files
    # for i in range(len(files)):
    #
    #     file_path, file_extension = os.path.splitext(files[i])
    #     file_name = file_path.split("/")[-1]
    #
    #     if file_extension in extensions:
    #         image = await files[i].read()  # <-- image

    files = file.files

    file_path, file_extension = os.path.splitext(files)
    file_name = file_path.split("/")[-1]

    if file_extension in extensions:
        image = await files.read()  # <-- image

    image = return_img_with_keypoints(image, file_name)

    res, im_png = cv2.imencode(".png", image)
    return StreamingResponse(io.BytesIO(im_png.tobytes()), media_type="image/png")