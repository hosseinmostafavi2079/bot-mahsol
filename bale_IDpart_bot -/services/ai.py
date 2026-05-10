import httpx
import json
from openai import OpenAI
from config import Config

class AIService:
    def __init__(self):
        # تنظیم کلاینت برای اتصال مستقیم (بدون پروکسی)
        http_client = httpx.Client(
            timeout=120.0,
            follow_redirects=True,
            verify=False,
            # --- مهم: اگر فیلتر نیست، حتما False باشد ---
            trust_env=False  
            # --------------------------------------------
        )
        
        self.client = OpenAI(
            base_url="https://api.gapgpt.app/v1",
            api_key=Config.GAP_API_KEY,
            http_client=http_client,
            max_retries=1
        )

        self.internal_links_data = """
        - صفحه اصلی: https://idpart.ir/
        - فروشگاه: https://idpart.ir/shop/
        - تماس با ما: https://idpart.ir/contact-us/
        - وبلاگ: https://idpart.ir/blog/
        - دسته بندی قطعات یخچال: https://idpart.ir/product-category/refrigerator-spare-parts/
        - دسته بندی قطعات ماشین لباسشویی : https://idpart.ir/product-category/washing-machine-spare-parts/
        - دسته بندی قطعات ماشین ظرفشویی: https://idpart.ir/product-category/dishwasher-spare-parts/
        """

    def _send_request(self, system_msg, user_msg):
        try:
            # نکته: stream=False را حذف کردیم چون باعث خطا شد
            response = self.client.chat.completions.create(
                model="gpt-5-mini",
                messages=[
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": user_msg}
                ],
                temperature=0.6
            )
            
            # حالت ۱: اگر خروجی آبجکت استاندارد OpenAI باشد
            if hasattr(response, 'choices') and len(response.choices) > 0:
                return response.choices[0].message.content.strip()
            
            # حالت ۲: اگر خروجی به صورت رشته (String) باشد (مشکل شما)
            if isinstance(response, str):
                # اگر رشته حاوی "data:" باشد یعنی فرمت SSE است و باید پارس شود
                if "data: {" in response:
                    full_text = ""
                    # خط به خط پردازش می‌کنیم
                    for line in response.split('\n'):
                        line = line.strip()
                        # خطوطی که با data: شروع می‌شوند حاوی JSON هستند
                        if line.startswith('data: ') and line != 'data: [DONE]':
                            try:
                                json_str = line.replace('data: ', '')
                                data = json.loads(json_str)
                                # استخراج متن از داخل JSON
                                if 'choices' in data and len(data['choices']) > 0:
                                    delta = data['choices'][0].get('delta', {})
                                    content = delta.get('content', '')
                                    if content:
                                        full_text += content
                            except:
                                pass # اگر خطی خطا داشت نادیده بگیر
                    return full_text.strip()
                
                # اگر رشته معمولی بود
                return response.strip()

            print(f"⚠️ Unknown response format: {type(response)}")
            return None

        except Exception as e:
            print(f"⚠️ AI Connection Error: {e}")
            return None

    def generate_slug(self, product_name):
        # تولید URL Slug بهینه برای سئو (کوتاه و شامل کلمات کلیدی انگلیسی)
        sys = "You are a specialized SEO URL generator."
        usr = f"Create a short, SEO-friendly English URL slug for: '{product_name}'. Use lowercase, hyphens only. Remove stop words."
        result = self._send_request(sys, usr)
        if result:
            return result.replace(" ", "-").lower()
        return None

    def generate_short_desc(self, product_name):
        print(f"LOG: Generating SHORT DESC for {product_name}...")
        
        # System Prompt: متخصص قطعات لوازم خانگی
        sys = 'You are an expert SEO Copywriter for "ID Part" (Appliance Spare Parts Specialist for Refrigerators, Washing Machines, and Dishwashers). You MUST output in PERSIAN only.'
        
        # User Prompt: توضیح کوتاه محصول
        usr = (
            f"Write a trustworthy, 2-line Persian product summary for: '{product_name}'.\n"
            "Focus on: Compatibility with appliances, Build Quality, and Reliable Performance.\n"
            "Keywords to include: [کیفیت ساخت بالا, سازگاری کامل, آیدی پارت].\n"
            "Strict Rules: NO emojis. NO price. Max 2 lines."
        )
        
        return self._send_request(sys, usr)


    def generate_long_desc(self, product_name):
        print(f"LOG: Generating LONG DESC with FAQ for {product_name}...")
        
        # System Prompt: متخصص سئو قطعات لوازم خانگی
        sys = 'You are a Senior Technical Writer & SEO Specialist for "ID Part" (Professional Spare Parts Store for Refrigerators, Washing Machines, and Dishwashers). Output in PERSIAN only.'
        
        usr = (
            f"Act as a Senior SEO Content Specialist and Product Copywriter for 'ID Part'.\n"
            f"Write a comprehensive, HTML-formatted product page for: '{product_name}'.\n\n"

            "**CRITICAL RULE (NEGATIVE CONSTRAINT):**\n"
            "**NEVER mention unrealistic claims or price fluctuations in the text.**\n"
            "Focus ONLY on technical specifications, compatibility with appliance models, material quality, durability, installation notes, and usage scenarios.\n\n"

            "**Strategy 1: Dynamic Content Generation**\n"
            "ID Part specializes in spare parts for home appliances. You must:\n"
            "1. **Analyze the Item:** Detect whether '{product_name}' is related to:\n"
            "   - **Refrigerator Parts** (thermostat, sensor, fan motor, defrost heater, door gasket)\n"
            "   - **Washing Machine Parts** (drain pump, belt, motor, inlet valve, shock absorber)\n"
            "   - **Dishwasher Parts** (spray arm, circulation pump, inlet valve, heating element)\n"
            "2. **Generate 3–4 Dynamic H3 Headers** strictly relevant to THIS item.\n"
            "   Examples:\n"
            "   - Compatibility with appliance models\n"
            "   - Build quality and durability\n"
            "   - Performance and operational efficiency\n"
            "   - Installation and maintenance considerations\n"
            "3. **Dynamic FAQ:** Generate 3 real user questions relevant to THIS exact spare part (compatibility, installation, symptoms of failure, etc.).\n\n"

            "**Strategy 2: Smart Internal Linking**\n"
            "You have access to the following link database:\n"
            f"{self.internal_links_data}\n"
            "**Linking Instructions:**\n"
            "1. Detect intent and link naturally to relevant pages such as:\n"
            "   - قطعات یخچال\n"
            "   - قطعات ماشین لباسشویی\n"
            "   - قطعات ماشین ظرفشویی\n"
            "   - پمپ تخلیه و موتور\n"
            "   - سنسور و ترموستات\n"
            "2. Embed **3–5 internal links** naturally inside paragraphs using HTML <a> tags.\n"
            "3. Links must be contextually meaningful, never forced.\n\n"

            "**Strategy 3: HTML Structure & Tone**\n"
            "Output strictly in raw HTML format (No <html>/<body> tags).\n"
            "Tone: Technical, Professional, Helpful, Detail-Oriented.\n\n"

            f"<h2>بررسی تخصصی و خرید {product_name}</h2>\n"
            "<p>[Write a strong introduction explaining the role of this spare part in the appliance and why choosing a quality replacement part from ID Part is important for performance and longevity.]</p>\n\n"

            "<h3>[Generate a relevant header: e.g., 'سازگاری با مدل‌های مختلف دستگاه']</h3>\n"
            "<p>[Explain compatibility with different appliance models and brands. Mention common usage scenarios. Embed internal links naturally.]</p>\n\n"

            "<h3>[Generate a relevant header: e.g., 'کیفیت ساخت و دوام قطعه']</h3>\n"
            "<p>[Explain materials, durability, resistance to heat/moisture, and how this affects appliance performance.]</p>\n\n"

            "<h3>مشخصات فنی کلیدی</h3>\n"
            "<ul>\n"
            "  <li><strong>نوع قطعه:</strong> [Explain the exact function of the component]</li>\n"
            "  <li><strong>سازگاری:</strong> [Compatible appliance types or models]</li>\n"
            "  <li><strong>کیفیت ساخت:</strong> [Material quality and durability]</li>\n"
            "</ul>\n\n"

            "<h3>نکات مهم در نصب و نگهداری</h3>\n"
            "<p>برای عملکرد صحیح این قطعه، توصیه می‌شود نصب آن توسط تکنسین یا فرد آشنا با تعمیرات لوازم خانگی انجام شود. استفاده از قطعات باکیفیت می‌تواند عمر مفید دستگاه شما را افزایش داده و از خرابی‌های مجدد جلوگیری کند.</p>\n\n"

            "<h3>این قطعه مناسب چه کاربرانی است؟</h3>\n"
            "<p>[Explain who needs this part: repair technicians, service centers, or users repairing home appliances.]</p>\n\n"

            f"<h3>چرا {product_name} را از آیدی پارت تهیه کنیم؟</h3>\n"
            "<p>مجموعه آیدی پارت با تمرکز بر تامین قطعات یدکی لوازم خانگی مزایای زیر را ارائه می‌دهد:</p>\n"
            "<ul>\n"
            "  <li>تامین انواع قطعات یدکی یخچال، ماشین لباسشویی و ماشین ظرفشویی</li>\n"
            "  <li>کیفیت ساخت بالا و سازگاری دقیق با دستگاه‌ها</li>\n"
            "  <li>تنوع قطعات برای مدل‌های مختلف برندهای بازار</li>\n"
            "  <li>مشاوره برای انتخاب قطعه مناسب تعمیرات</li>\n"
            "</ul>\n\n"

            "<h3>سوالات متداول (FAQ)</h3>\n"
            "<div class='faq-section'>\n"
            "  <p><strong>[Question 1: How do I know this part is compatible with my appliance model?]</strong><br>[Clear practical answer]</p>\n"
            "  <p><strong>[Question 2: Can this part be installed without a technician?]</strong><br>[Answer]</p>\n"
            "  <p><strong>[Question 3: What are the common symptoms indicating this part needs replacement?]</strong><br>[Answer]</p>\n"
            "</div>\n\n"

            "**Final Constraints:**\n"
            "- Language: Persian (Farsi).\n"
            "- Output: Clean HTML only.\n"
            "- Tone: Expert, Technical, Reliable.\n"
            "- Focus on compatibility, durability, and appliance performance.\n"
        )

        return self._send_request(sys, usr)
