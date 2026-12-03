
import os
import time
import requests

from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv


# ==========================================
# 1. 环境变量
# ==========================================

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
DATABASE_ID = os.getenv("DATABASE_ID")

NOTION_API_URL = "https://api.notion.com/v1"

CHINA_TZ = ZoneInfo("Asia/Shanghai")

headers = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28"
}

# 请求超时时间
REQUEST_TIMEOUT = 30


# ==========================================
# 2. 获取中国时间
# ==========================================

def get_china_now():
    """获取当前中国时间 UTC+8"""
    return datetime.now(CHINA_TZ)


def get_china_date():
    """获取当前中国日期"""
    return get_china_now().strftime("%Y-%m-%d")


# ==========================================
# 3. 检查环境及打印日志
# ==========================================

def validate_config():
    if not NOTION_TOKEN:
        raise ValueError("Missing NOTION_TOKEN environment variable")

    if not DATABASE_ID:
        raise ValueError("Missing DATABASE_ID environment variable")


def print_time_info():
    china_now = get_china_now()
    utc_now = datetime.now(ZoneInfo("UTC"))

    print("=" * 50)
    print("Notion Data Sync")
    print(f"UTC time:   {utc_now.isoformat()}")
    print(f"China time: {china_now.isoformat()}")
    print(f"Target date: {china_now.strftime('%Y-%m-%d')}")
    print("=" * 50)


# ==========================================
# 4. 查询数据库
# ==========================================

def check_existing_page(today_date):
    """
    查询 Notion 数据库，
    检查当天是否已经存在页面。
    """

    url = f"{NOTION_API_URL}/databases/{DATABASE_ID}/query"

    query_payload = {
        "filter": {
            "property": "Date",
            "date": {
                "equals": today_date
            }
        }
    }

    try:
        response = requests.post(
            url,
            json=query_payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()
        results = data.get("results", [])

        if results:
            print(f"Page for {today_date} already exists.")
            return True

        print(f"No page found for {today_date}.")
        return False

    except requests.RequestException as e:
        print(f"Database query failed: {e}")
        raise


# ==========================================
# 5. 创建 Notion 页面
# ==========================================

def create_page(today_date):

    url = f"{NOTION_API_URL}/pages"

    data = {
        "parent": {
            "database_id": DATABASE_ID
        },
        "properties": {
            "Name": {
                "title": [
                    {
                        "text": {
                            "content": today_date
                        }
                    }
                ]
            },
            "Date": {
                "date": {
                    "start": today_date
                }
            }
        }
    }

    response = requests.post(
        url,
        json=data,
        headers=headers,
        timeout=REQUEST_TIMEOUT
    )

    return response


# ==========================================
# 6. 创建页面及重试
# ==========================================

def create_page_with_retry(today_date, retries=3, delay=3):

    for attempt in range(1, retries + 1):

        try:
            response = create_page(today_date)

            if response.status_code in (200, 201):
                print(f"Page created successfully for {today_date}.")
                print(f"Notion page ID: {response.json().get('id')}")
                return True

            print(
                f"Attempt {attempt} failed: "
                f"{response.status_code} - {response.text}"
            )

        except requests.RequestException as e:
            print(f"Attempt {attempt} request error: {e}")

        if attempt < retries:
            print(f"Retrying in {delay} seconds...")
            time.sleep(delay)

    print("Max retry attempts reached. Failed to create page.")
    return False


# ==========================================
# 7. 主逻辑
# ==========================================

def main():

    validate_config()

    print_time_info()

    # 固定本次运行的目标日期
    today_date = get_china_date()

    # 检查当天页面是否已经存在
    if check_existing_page(today_date):
        print(f"Page for {today_date} already exists. Skipping.")
        return

    # 不存在则创建
    success = create_page_with_retry(today_date)

    if not success:
        raise RuntimeError(
            f"Failed to create Notion page for {today_date}"
        )

    print("Notion synchronization completed.")


# ==========================================
# 8. 程序入口
# ==========================================

if __name__ == "__main__":
    main()
