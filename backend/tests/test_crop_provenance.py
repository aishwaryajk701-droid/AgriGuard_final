import pytest
from backend.app.services.crop_recommender import CropRecommenderEngine

def test_crop_provenance_metadata():
    """Each crop entry must contain provenance metadata.
    - `source_verified` must be a bool (default False).
    - `source_url` must be None when not verified.
    """
    for crop in CropRecommenderEngine.CROPS_CATALOG:
        assert 'source_verified' in crop, f"Missing source_verified in {crop.get('name')}"
        assert isinstance(crop['source_verified'], bool), f"source_verified not bool in {crop.get('name')}"
        assert 'source_url' in crop, f"Missing source_url in {crop.get('name')}"
        if not crop['source_verified']:
            assert crop['source_url'] is None, f"Unverified crop {crop.get('name')} should have source_url None"
