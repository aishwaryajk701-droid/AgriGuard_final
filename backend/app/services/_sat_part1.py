import os
import json
import logging
import io
import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, List

import ee
from PIL import Image

from app.config import settings
from app.services.geo_utils import compute_polygon_area_hectares

logger = logging.getLogger(__name__)

HAS_GEE = False
_GEE_INIT_ATTEMPTED = False


def gee_initialize(force=False):
    global HAS_GEE, _GEE_INIT_ATTEMPTED
    if _GEE_INIT_ATTEMPTED and not force:
        return HAS_GEE
    _GEE_INIT_ATTEMPTED = True
    try:
        json_path = getattr(settings, 'EE_SERVICE_ACCOUNT_JSON', None)
        if json_path and os.path.exists(json_path):
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = json_path
        ee_project = getattr(settings, 'EE_PROJECT', 'agrigaurd-new')
        ee.Initialize(project=ee_project)
        if json_path and os.path.exists(json_path):
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = json_path
        test = ee.Image('COPERNICUS/S2/20210101T100000').first()
        test.get('system:index').getInfo()
        HAS_GEE = True
        logger.info('GEE initialized and verified successfully (project=%s)', ee_project)
    except Exception as exc:
        logger.warning('GEE initialization failed: %s', exc)
        HAS_GEE = False
    return HAS_GEE
