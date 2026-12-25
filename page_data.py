import os
import sys

from scrapingbee import ScrapingBeeClient

from find_path import page_values

client = ScrapingBeeClient(api_key=os.environ["SCRAPINGBEE_API_KEY"])
page_html = client.html_api(sys.argv[1], params={"render_js": True}, retries=3).text
values = page_values(page_html)

price = values["['ItemDetail']['FinalPrice']"]
shipping = values["['ItemDetail']['ShippingCharge']"]
if shipping > 0.01:  # 0.01 means free shipping
    price = round(price - shipping, 2)
print("price:", price)
print("rating:", values["['ItemDetail']['Review']['RatingOneDecimal']"])
