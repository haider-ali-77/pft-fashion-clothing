from fastapi import APIRouter
from pydantic import BaseModel

recommend_dresses_router = APIRouter()

class Item(BaseModel):
    garment_category: str
    display_name: str
    predicted_features: str

@recommend_dresses_router.post("/recommend_dresses")
async def get_recommended_dresses(request: Item):
    """
        takes garment category, display name, predicted features and returns similar dresses
    Args:
        file: dictionary containing garment category, display name, predicted features
    Returns:
        dict: dictionary containing garment category and similar dresses
    """

    garment_category = request.garment_category
    display_name = request.display_name
    predicted_features = request.predicted_features

    # # recommend dresses from DB
    # matching_data_db = matching_data_db(garment_category= garment_category,
    #                                     display_name=display_name,
    #                                     predicted_features=predicted_features)
    # response = matching_data_db

    dummy_response = {'Garment category': 'Dress',
                        'similar_dresses': [{'Sleeves': ['image1.png', 'image3.png', 'image5.png', 'image7.png'],
                                             'Neckline': ['image2.png', 'image6.png', 'image4.png'],
                                             'Length': ['image6.png', 'image3.png', 'image2.png', 'image1.png'],
                                             'Pattern': ['image2.png'],
                                             'style': ['image2.png', 'image7.png'],
                                             'Extra_features': ['image2.png', 'image4.png', 'image6.png', 'image8.png'],
                                             }]}
    response = dummy_response
    return response