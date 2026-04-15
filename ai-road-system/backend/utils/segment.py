def get_segment_id(lat: float, lon: float, precision: int = 3) -> str:
    lat_r = round(lat, precision)
    lon_r = round(lon, precision)
    return f"{lat_r}_{lon_r}"
