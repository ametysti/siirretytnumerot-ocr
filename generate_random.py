import random
import requests

def generate_finnish_number():
    prefixes = ['04', '05']
    prefix = random.choice(prefixes)
    suffix = ''.join(str(random.randint(0, 9)) for _ in range(8))
    return prefix + suffix

def lookup_operator(number):
    url = f"http://127.0.0.1:5000/lookup?number={number}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get('operator', 'Operator field not found in response')
    except requests.exceptions.RequestException as e:
        return f"Error: {str(e)}"

# Generate a random Finnish number
random_number = generate_finnish_number()
print(f"Generated number: {random_number}")

# Fetch and display only the operator information
operator = lookup_operator(random_number)
print(f"Operator: {operator}")