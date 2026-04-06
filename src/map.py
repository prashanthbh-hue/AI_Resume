from opencage.geocoder import OpenCageGeocode
key = '6aa267c43f394a6ba3bd5bb8d4fb6e84'
geocoder = OpenCageGeocode(key)
def get_state(location):
    results = geocoder.geocode(location)
    if results:
        return results[0]['components'].get('state')
    return None
