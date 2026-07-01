import os
import sys

from fastapi import FastAPI

from routes.dress_kepoints import dress_keypoints_router
from routes.recommend_dresses import recommend_dresses_router
from routes.draw_keypoints import draw_keypoints_router

app = FastAPI(title="FeatureTagging")

app.include_router(dress_keypoints_router)
app.include_router(recommend_dresses_router)
app.include_router(draw_keypoints_router)