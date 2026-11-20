class SatelliteService:
    """
    Real Sentinel-2 imagery via Google Earth Engine, with automatic fallback

    to the Copernicus CDSE / Sentinel Hub Process API when GEE is

    unreachable, rate-limited, or times out.

    """

    @classmethod

    def _get_ee_polygon(cls, boundary_geojson):
        try:

            if not boundary_geojson or isinstance(boundary_geojson, (int, float)):
                return None

            if isinstance(boundary_geojson, str):
                boundary_dict = json.loads(boundary_geojson)
