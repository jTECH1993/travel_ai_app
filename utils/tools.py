import requests
import json
from .config import RAPIDAPI_KEY, RAPIDAPI_HOST_WEATHER, RAPIDAPI_HOST_CURRENCY, RAPIDAPI_HOST_PLACES

def get_weather(city: str, country: str) -> str:
    """
    Get current weather or forecast for the selected city and country.
    """
    if not RAPIDAPI_KEY or RAPIDAPI_KEY == "your_rapidapi_key_here":
        return f"Weather in {city}, {country}: Temperature: 28°C, Condition: Sunny, Humidity: 60%, Wind: 10km/h. Travel advice: Great weather for outdoor activities."
        
    url = f"https://{RAPIDAPI_HOST_WEATHER}/city"
    querystring = {"city": city, "lang": "EN"}
    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST_WEATHER
    }
    
    try:
        response = requests.get(url, headers=headers, params=querystring, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        temp = data.get('main', {}).get('temp', 'N/A')
        condition = data.get('weather', [{}])[0].get('description', 'N/A')
        humidity = data.get('main', {}).get('humidity', 'N/A')
        wind = data.get('wind', {}).get('speed', 'N/A')
        
        if isinstance(temp, (int, float)):
            if temp > 200: # Kelvin
                temp_c = temp - 273.15
                temp_f = (temp_c * 9/5) + 32
            elif temp > 60: # Fahrenheit
                temp_f = temp
                temp_c = (temp - 32) * 5/9
            else: # Celsius
                temp_c = temp
                temp_f = (temp * 9/5) + 32
            temp_str = f"{temp_c:.1f}°C / {temp_f:.1f}°F"
        else:
            temp_str = temp
        
        return f"Weather in {city}, {country}: Temperature: {temp_str}, Condition: {condition}, Humidity: {humidity}%, Wind speed: {wind}. Travel advice: Check local forecast closer to the date."
    except Exception as e:
        return f"Weather Agent: OpenWeather API unavailable ({str(e)}), fallback estimate used. Assume mild conditions and pack layers."

def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    """
    Convert travel cost from one currency to another.
    """
    if not RAPIDAPI_KEY or RAPIDAPI_KEY == "your_rapidapi_key_here":
        rates = {"USD": 1.0, "EUR": 0.9, "GBP": 0.78, "PKR": 280.0, "AED": 3.67}
        if from_currency in rates and to_currency in rates:
            converted = (amount / rates[from_currency]) * rates[to_currency]
            return f"{amount} {from_currency} is approximately {converted:.2f} {to_currency}."
        return f"Could not convert {amount} {from_currency} to {to_currency} using mock rates."

    url = f"https://{RAPIDAPI_HOST_CURRENCY}/convert"
    querystring = {"from": from_currency, "to": to_currency, "amount": amount}
    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST_CURRENCY
    }
    
    try:
        response = requests.get(url, headers=headers, params=querystring, timeout=5)
        response.raise_for_status()
        data = response.json()
        result = data.get('result', amount)
        return f"{amount} {from_currency} is approximately {result:.2f} {to_currency}."
    except Exception as e:
        return f"Currency Agent: Currency Conversion API unavailable ({str(e)}), fallback estimate used. Please check live rates manually."

def get_attractions(city: str, country: str) -> str:
    """
    Suggest famous tourist places, restaurants, landmarks, or activities in the selected city.
    """
    if not RAPIDAPI_KEY or RAPIDAPI_KEY == "your_rapidapi_key_here":
        return (f"Top attractions in {city}, {country}:\n"
                f"1. City Center Square - Main historical hub (High Priority)\n"
                f"2. Local Museum - Great cultural artifacts (Medium Priority)\n"
                f"3. Grand Park - Perfect for a relaxing afternoon (Medium Priority)\n"
                f"4. River Walk / Seaside Promenade - Scenic views (High Priority)\n"
                f"5. Central Market - Local food and shopping (High Priority)")
                
    url = f"https://{RAPIDAPI_HOST_PLACES}/api/v1/hotels/searchDestination"
    querystring = {"query": f"{city}"}
    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST_PLACES
    }
    
    try:
        response = requests.get(url, headers=headers, params=querystring, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        attractions = []
        # The booking.com API returns destinations/hotels in 'data' list
        for i, item in enumerate(data.get('data', [])[:5]):
            name = item.get('name', 'Destination')
            country_res = item.get('country', '')
            attractions.append(f"{i+1}. {name} {country_res} (Search match)")
            
        if attractions:
            return f"Top attractions in {city}:\n" + "\n".join(attractions)
        else:
            return f"No specific attractions found for {city} via API. Consider exploring the city center, local museums, and popular parks."
            
    except Exception as e:
        return f"Attractions Agent: Places API unavailable ({str(e)}), fallback estimate used. Recommended: City center, historical landmarks, and main tourist districts."

def calculate_budget(days: int, adults: int, children: int, hotel_per_night: float, food_per_day: float, transport_total: float, activities_total: float, currency: str, travel_style: str) -> str:
    """
    Calculate total estimated trip budget based on days, travelers, and style.
    """
    total_people = adults + children
    if total_people <= 0:
        total_people = 1
        
    multiplier = 1.0
    if travel_style.lower() == "budget":
        multiplier = 0.5
    elif travel_style.lower() == "luxury":
        multiplier = 3.0
        
    rooms_needed = max(1, (total_people + 1) // 2)
    hotel_cost = hotel_per_night * days * rooms_needed * multiplier
    
    food_cost = food_per_day * days * total_people * multiplier
    activities_cost = activities_total * total_people * multiplier
    total_transport = transport_total * max(1, total_people * 0.5) * multiplier
    
    total_cost = hotel_cost + food_cost + total_transport + activities_cost
    
    category = "Medium"
    if total_cost < (100 * days * total_people):
        category = "Low"
    elif total_cost > (300 * days * total_people):
        category = "High"
        
    return (f"Estimated Budget for {days} days, {adults} Adults, {children} Children ({currency}):\n"
            f"- Hotel cost ({rooms_needed} rooms): {hotel_cost:.2f}\n"
            f"- Food cost: {food_cost:.2f}\n"
            f"- Transport cost: {total_transport:.2f}\n"
            f"- Activities cost: {activities_cost:.2f}\n"
            f"- Total cost: {total_cost:.2f}\n"
            f"- Budget category: {category}")
