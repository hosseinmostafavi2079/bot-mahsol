import json
import os
import jdatetime
from config import Config

class LimitManager:
    def __init__(self):
        # نام فایل ذخیره‌سازی
        self.file_name = "monthly_limits.json" 
        self.limit = Config.MONTHLY_UPLOAD_LIMIT

    def _load_data(self):
        if not os.path.exists(self.file_name):
            return {}
        try:
            with open(self.file_name, "r") as f:
                return json.load(f)
        except:
            return {}

    def _save_data(self, data):
        with open(self.file_name, "w") as f:
            json.dump(data, f)

    def can_upload(self, user_id):
        """بررسی می‌کند آیا کاربر در این ماه شمسی مجاز به آپلود هست یا خیر"""
        data = self._load_data()
        
        # دریافت سال و ماه شمسی (مثلاً 1405-01)
        current_month = jdatetime.datetime.now().strftime("%Y-%m") 
        user_id = str(user_id)

        if data.get("month") != current_month:
            data = {"month": current_month, "users": {}}
            self._save_data(data)
            return True

        user_count = data.get("users", {}).get(user_id, 0)
        
        if user_count >= self.limit:
            return False 
        return True 

    def increment(self, user_id):
        """یک عدد به تعداد آپلودهای این ماه شمسی کاربر اضافه می‌کند"""
        data = self._load_data()
        current_month = jdatetime.datetime.now().strftime("%Y-%m")
        user_id = str(user_id)

        if data.get("month") != current_month:
            data = {"month": current_month, "users": {}}
        
        if "users" not in data:
            data["users"] = {}

        current_count = data["users"].get(user_id, 0)
        data["users"][user_id] = current_count + 1
        
        self._save_data(data)
        return current_count + 1

limit_manager = LimitManager()
