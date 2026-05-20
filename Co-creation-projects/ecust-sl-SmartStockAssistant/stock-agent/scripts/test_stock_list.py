from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

import pandas as pd
import time


# 自动下载并管理 chromedriver
driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install())
)

# 新浪美股列表页
url = "https://vip.stock.finance.sina.com.cn/usstock/ustotal.php"

driver.get(url)

# 等页面加载
time.sleep(5)

all_data = []

page = 1

while True:

    print(f"\n正在抓取第 {page} 页...")

    time.sleep(3)

    # 找到所有行
    rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")

    print(f"本页行数: {len(rows)}")

    # 如果没有数据
    if len(rows) == 0:
        print("没有找到数据，结束")
        break

    page_count = 0

    for row in rows:

        try:
            tds = row.find_elements(By.TAG_NAME, "td")

            # 至少要有2列
            if len(tds) < 2:
                continue

            # 股票代码
            symbol = tds[0].text.strip()

            # 中文名称
            name_cn = tds[1].text.strip()

            # 跳过空数据
            if not symbol:
                continue

            all_data.append({
                "symbol": symbol,
                "name_cn": name_cn
            })

            page_count += 1

        except Exception as e:
            print("解析行失败:", e)

    print(f"本页抓取: {page_count}")
    print(f"累计数据: {len(all_data)}")

    # 翻页
    try:

        # 找“下一页”
        next_btn = driver.find_element(By.LINK_TEXT, "下一页")

        # 点击下一页
        next_btn.click()

        page += 1

        # 等待页面刷新
        time.sleep(5)

    except Exception as e:

        print("\n翻页结束")
        print(e)

        break


# 关闭浏览器
driver.quit()

# 转 DataFrame
df = pd.DataFrame(all_data)

# 去重
df = df.drop_duplicates()

# 导出 CSV
output_file = "us_stocks.csv"

df.to_csv(
    output_file,
    index=False,
    encoding="utf-8-sig"
)

print("\n====================")
print("抓取完成")
print(f"总数据量: {len(df)}")
print(f"文件已保存: {output_file}")
print("====================")

print(df.head())