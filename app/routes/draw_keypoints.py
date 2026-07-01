from fastapi import APIRouter, File, UploadFile
import os
import io
from starlette.responses import StreamingResponse

from main import show_keypoints

draw_keypoints_router = APIRouter()

@draw_keypoints_router.post("/draw_keypoints")
async def draw_dress_keypoints(file: UploadFile = File(...)):
    """
        takes an images, detects the dress and its keypoints, predicts features
        using key-points and draws key-points.
    Args:
        file: image
    Returns:
        file: image with key-points.
    """
    file_path, file_extension = os.path.splitext(file.filename)
    file_name = file_path.split("/")[-1]

    image = await file.read()  # <-- image

    import numpy as np
    print(np.shape(image))
    image = np.array(image)
    print(np.shape(image))

    # image = show_keypoints(image)

    return StreamingResponse(io.BytesIO(image.tobytes()), media_type="image/png")

