import requests
from bs4 import BeautifulSoup
import re
from io import BytesIO
from PIL import Image, ImageEnhance
import pytesseract
import numpy as np
import cv2
from flask import Flask, request, jsonify

app = Flask(__name__)

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

@app.route('/lookup', methods=['GET'])
def lookup():
    phone_number = request.args.get('number')
    
    if not phone_number:
        return jsonify({"error": "Missing 'number' query parameter"}), 400
    
    phone_number = phone_number.replace(" ", "").replace("-", "")
    
    if len(phone_number) < 10:
        return jsonify({"error": "Please provide a valid phone number (at least 10 digits)"}), 400
    
    prefix = phone_number[:3]
    number = phone_number[3:]
    
    endpoint = "https://siirretytnumerot.fi/QueryServlet"
    
    form_data = {
        "PREFIX": prefix,
        "NUMBER": number,
        "Submit": "Hae",
        "LANGUAGE": "Finnish"
    }
    
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
    }
    
    response = requests.post(endpoint, data=form_data, headers=headers)
    
    if response.status_code != 200:
        return jsonify({"error": f"Request failed with status code: {response.status_code}"}), 500
    
    soup = BeautifulSoup(response.text, 'html.parser')
    img_tag = soup.find('img', src=re.compile(r'QueryServlet'))
    
    if not img_tag:
        return jsonify({"error": "Image tag not found"}), 404
    
    src = img_tag['src']
    
    image_data = get_image_from_query_servlet(src)
    
    if image_data:
        extracted_text = extract_text_from_img(image_data)
        
        operator, teleyritystunniste = extract_operator_info(extracted_text)
        
        return jsonify({
            "phone_number": phone_number,
            "operator": operator,
            "operator_id": teleyritystunniste
        })
        
    else:
        return jsonify({"error": "Failed to get image"}), 500

def get_image_from_query_servlet(param):
    img_url = f"https://siirretytnumerot.fi/{param}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
    }
    
    response = requests.get(img_url, headers=headers)
    
    if response.status_code == 200:
        return response.content
    else:
        print(f"Failed to download image: {response.status_code}")
        return None

def extract_text_from_img(image_data):
    try:
        image = Image.open(BytesIO(image_data))
        gray = image.convert('L')
        
        enhancer = ImageEnhance.Contrast(gray)

        high_contrast = enhancer.enhance(3.0)
        high_contrast_np = np.array(high_contrast)

        _, pil_thresh = cv2.threshold(high_contrast_np, 150, 255, cv2.THRESH_BINARY)
        
        text = pytesseract.image_to_string(pil_thresh, config='--psm 6').strip()
        return text
        
    except Exception as e:
        print(f"Error processing image: {e}")
        return ""

def extract_operator_info(text):
    operator = "Not found"
    teleyritystunniste = "Not found"
    
    operator_pattern = r'operaattori on\s+([^(]+)'
    operator_match = re.search(operator_pattern, text, re.IGNORECASE)
    
    if operator_match:
        operator = operator_match.group(1).strip()
    
    teleyritystunniste_pattern = r'teleyritystunniste\s+(\d+)'
    teleyritystunniste_match = re.search(teleyritystunniste_pattern, text, re.IGNORECASE)
    
    if teleyritystunniste_match:
        teleyritystunniste = teleyritystunniste_match.group(1)
    else:
        parentheses_pattern = r'\((\d+)\)'
        parentheses_match = re.search(parentheses_pattern, text)
        if parentheses_match:
            teleyritystunniste = parentheses_match.group(1)
    
    return operator, teleyritystunniste

if __name__ == '__main__':
    app.run(debug=True)