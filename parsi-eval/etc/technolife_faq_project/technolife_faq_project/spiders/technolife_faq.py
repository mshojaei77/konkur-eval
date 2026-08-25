import scrapy
from scrapy.spiders import CrawlSpider, Rule
from scrapy.linkextractors import LinkExtractor
from scrapy.exporters import CsvItemExporter
import re
from urllib.parse import urlparse

class FAQItem(scrapy.Item):
    question = scrapy.Field()
    answer = scrapy.Field()
    url = scrapy.Field()

class TechnolifeFAQSpider(CrawlSpider):
    name = 'technolife_faq'
    allowed_domains = ['technolife.ir']
    start_urls = ['https://www.technolife.ir']
    
    # Follow links within the domain, limit to depth 3
    rules = (
        Rule(LinkExtractor(allow_domains=allowed_domains), callback='parse_page', follow=True),
    )
    
    custom_settings = {
        'DEPTH_LIMIT': 3,
        'FEED_FORMAT': 'csv',
        'FEED_URI': 'technolife_faq.csv',
        'FEED_EXPORT_ENCODING': 'utf-8-sig',
        'FEED_EXPORTERS': {
            'csv': 'scrapy.exporters.CsvItemExporter',
        },
        'ROBOTSTXT_OBEY': True,
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'CONCURRENT_REQUESTS': 8,
        'DOWNLOAD_DELAY': 1,
    }
    
    def parse_page(self, response):
        # Extract FAQs using multiple methods
        faq_items = []
        
        # Method 1: Find the FAQ section by common heading texts
        possible_headings = [
            'پرسش‌های متداول', 'سوالات متداول', 'پرسش و پاسخ', 'سوالات رایج',
            'پرسش های متداول', 'سوال و جواب', 'FAQ'
        ]
        
        faq_heading = None
        for heading_text in possible_headings:
            heading = response.xpath(f'//h1[contains(text(), "{heading_text}")] | //h2[contains(text(), "{heading_text}")] | //h3[contains(text(), "{heading_text}")] | //h4[contains(text(), "{heading_text}")]').get()
            if heading:
                faq_heading = heading
                break
        
        # Method 2: Look for FAQ schema markup or common FAQ classes
        faq_divs = response.css('div[class*=faq], div[class*=accordion], section[class*=faq]')
        for div in faq_divs:
            questions = div.css('h3, h4, strong, dt, summary')
            for q in questions:
                question_text = q.css('::text').get()
                if question_text:
                    question_text = question_text.strip()
                    # Find answer - typically next paragraph or div
                    answer_selector = q.xpath('./following-sibling::p[1] | ./following-sibling::div[1] | ./following-sibling::dd[1] | ./following-sibling::span[1]')
                    if answer_selector:
                        answer_text = answer_selector.css('::text').get()
                        if answer_text:
                            answer_text = answer_text.strip()
                            if question_text and answer_text:
                                item = FAQItem()
                                item['question'] = question_text
                                item['answer'] = answer_text
                                item['url'] = response.url
                                yield item
        
        # Method 3: Look for patterns like question followed by answer
        paragraphs = response.css('p')
        for i in range(len(paragraphs) - 1):
            p_text = paragraphs[i].css('::text').get()
            next_p_text = paragraphs[i+1].css('::text').get()
            
            if p_text and next_p_text:
                p_text = p_text.strip()
                next_p_text = next_p_text.strip()
                
                # If paragraph ends with Persian question mark or has question-like format
                if (p_text.endswith('؟') or '?' in p_text) and not (next_p_text.endswith('؟') or '?' in next_p_text):
                    # Check if lengths are reasonable for Q&A pair
                    if len(p_text) < 200 and len(next_p_text) > 20:
                        item = FAQItem()
                        item['question'] = p_text
                        item['answer'] = next_p_text
                        item['url'] = response.url
                        yield item
        
        # Method 4: Look for FAQ schema in the HTML
        schema_faqs = response.css('div[itemtype*="schema.org/Question"]')
        for faq in schema_faqs:
            question = faq.css('[itemprop="name"]::text').get()
            answer = faq.css('[itemprop="acceptedAnswer"]::text, [itemprop="acceptedAnswer"] *::text').get()
            
            if question and answer:
                item = FAQItem()
                item['question'] = question.strip()
                item['answer'] = answer.strip()
                item['url'] = response.url
                yield item
                
        # Method 5: Look for WP FAQ Schema plugin structure
        faq_containers = response.css('.wp-block-yoast-faq-block, .schema-faq, .wp-faq-schema-wrap')
        for container in faq_containers:
            qa_pairs = container.css('.schema-faq-section, .faq-question')
            for pair in qa_pairs:
                question = pair.css('.schema-faq-question::text, .faq-question-title::text').get()
                answer = pair.css('.schema-faq-answer::text, .faq-answer-content::text').get()
                
                if question and answer:
                    item = FAQItem()
                    item['question'] = question.strip()
                    item['answer'] = answer.strip()
                    item['url'] = response.url
                    yield item