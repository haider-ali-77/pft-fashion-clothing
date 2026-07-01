__version__ = "0.6.1"

import os
import sys

from feature_tagging.person_detection.Efficient_det.efficientnet.model import EfficientNet
from feature_tagging.person_detection.Efficient_det.efficientnet.utils import (
    GlobalParams,
    BlockArgs,
    BlockDecoder,
    efficientnet,
    get_model_params,
)

