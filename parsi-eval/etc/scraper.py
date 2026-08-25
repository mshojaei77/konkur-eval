import requests
from bs4 import BeautifulSoup
import csv
import re

def scrape_faq(url):
    # Send HTTP request to the URL
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    response.encoding = 'utf-8'  # Ensure proper encoding for Persian text
    
    # Parse HTML content
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Method 1: Find the FAQ section by common heading texts
    faq_items = []
    
    # Look for various possible FAQ headings in Persian
    possible_headings = [
        'پرسش‌های متداول', 'سوالات متداول', 'پرسش و پاسخ', 'سوالات رایج',
        'پرسش های متداول', 'سوال و جواب', 'FAQ'
    ]
    
    faq_heading = None
    for heading_text in possible_headings:
        faq_heading = soup.find(lambda tag: tag.name in ['h1', 'h2', 'h3', 'h4'] and heading_text in tag.text)
        if faq_heading:
            break
    
    # Method 2: Look for FAQ schema markup or common FAQ classes
    if not faq_items:
        faq_divs = soup.find_all(['div', 'section'], class_=lambda c: c and ('faq' in c.lower() or 'accordion' in c.lower()))
        for div in faq_divs:
            # Look for question-answer patterns
            questions = div.find_all(['h3', 'h4', 'strong', 'dt', 'summary'])
            for q in questions:
                # Find the answer - could be next sibling or inside a dd/details tag
                a_tag = q.find_next(['p', 'div', 'dd', 'span'])
                if a_tag:
                    question_text = q.text.strip()
                    answer_text = a_tag.text.strip()
                    if question_text and answer_text:
                        faq_items.append({
                            'question': question_text,
                            'answer': answer_text
                        })
    
    # Method 3: If we found a heading, extract Q&A pairs after it
    if faq_heading and not faq_items:
        current_element = faq_heading.find_next()
        
        while current_element and current_element.name not in ['h1', 'h2', 'h3']:
            # Check if this could be a question
            is_question = False
            if current_element.name in ['strong', 'b', 'h4']:
                is_question = True
            elif current_element.name == 'p' and (current_element.find('strong') or '?' in current_element.text or '؟' in current_element.text):
                is_question = True
            
            if is_question:
                question_text = current_element.text.strip()
                
                # Find answer - typically the next paragraph or div
                answer_element = current_element.find_next(['p', 'div'])
                if answer_element and answer_element.name in ['p', 'div']:
                    answer_text = answer_element.text.strip()
                    
                    # Add if both question and answer are non-empty
                    if question_text and answer_text and (question_text != answer_text):
                        faq_items.append({
                            'question': question_text,
                            'answer': answer_text
                        })
            
            current_element = current_element.find_next()
    
    # Method 4: Look for patterns like question followed by answer throughout the document
    if not faq_items:
        paragraphs = soup.find_all('p')
        for i in range(len(paragraphs) - 1):
            p_text = paragraphs[i].text.strip()
            next_p_text = paragraphs[i+1].text.strip()
            
            # If paragraph ends with Persian question mark or has question-like format
            if (p_text.endswith('؟') or '?' in p_text) and not (next_p_text.endswith('؟') or '?' in next_p_text):
                # Check if the length is reasonable for a Q&A pair
                if len(p_text) < 200 and len(next_p_text) > 20:
                    faq_items.append({
                        'question': p_text,
                        'answer': next_p_text
                    })
    
    # Method 5: Look for FAQ schema in the HTML
    schema_faqs = soup.find_all('div', {'itemtype': 'https://schema.org/Question'})
    for faq in schema_faqs:
        question = faq.find(['h3', 'span'], {'itemprop': 'name'})
        answer = faq.find(['div', 'span'], {'itemprop': 'acceptedAnswer'})
        if question and answer:
            faq_items.append({
                'question': question.text.strip(),
                'answer': answer.text.strip()
            })
    
    return faq_items

def save_to_csv(faq_items, filename):
    # Save extracted data to CSV
    with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        fieldnames = ['question', 'answer']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        for item in faq_items:
            writer.writerow(item)
    
    print(f"Data saved to {filename}")

if __name__ == "__main__":
    # URL of the webpage
    url = "https://www.technolife.ir/blog/مشکل-اینترنت-شیائومی/"
    
    # Scrape FAQ items
    faq_items = scrape_faq(url)
    
    if faq_items:
        print(f"Found {len(faq_items)} FAQ items")
        # Save to CSV
        save_to_csv(faq_items, "xiaomi_internet_faq.csv")
    else:
        print("No FAQ items found")
        
        # If no FAQ items found, try to get the URL content and save it for inspection
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers)
            response.encoding = 'utf-8'
            
            with open("page_content.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            print("Page content saved to page_content.html for inspection")
        except Exception as e:
            print(f"Error saving page content: {e}")