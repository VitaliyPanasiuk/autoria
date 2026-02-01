from typing import Tuple, List


def validate_car_data(data: dict) -> Tuple[bool, List[str]]:
    missing_fields = []
    
    title = data.get('title')
    if not title or title == "No Title" or (isinstance(title, str) and title.strip() == ""):
        missing_fields.append('title')
    
    price_usd = data.get('price_usd')
    if price_usd is None or price_usd == 0:
        missing_fields.append('price_usd')
    
    odometer = data.get('odometer')
    if odometer is None or odometer == 0:
        missing_fields.append('odometer')
    
    username = data.get('username')
    if not username or username == "Unknown" or (isinstance(username, str) and username.strip() == ""):
        missing_fields.append('username')
    
    phone_number = data.get('phone_number')
    if phone_number is None or phone_number == 0:
        missing_fields.append('phone_number')
    
    image_url = data.get('image_url')
    if not image_url or (isinstance(image_url, str) and image_url.strip() == ""):
        missing_fields.append('image_url')
    
    is_valid = len(missing_fields) == 0
    return is_valid, missing_fields
