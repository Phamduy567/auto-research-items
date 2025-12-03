import requests
from bs4 import BeautifulSoup
import Levenshtein
from tabulate import tabulate

SERPAPI_KEY = "YOUR_API_KEY"  # đặt key serpapi của bạn vào đây


# --- Crawl thông tin sản phẩm ---
def scrape_product_info(url):
    try:
        html = requests.get(url, timeout=6).text
    except:
        return None, None

    soup = BeautifulSoup(html, "html.parser")

    # --- Tìm giá ---
    price_text = None
    price_candidates = soup.find_all(text=lambda t: t and ("₫" in t or "$" in t))
    if price_candidates:
        price_text = price_candidates[0].strip()

    # --- Tìm thông số ---
    specs = {}
    for row in soup.find_all("tr"):
        cols = row.find_all(["td", "th"])
        if len(cols) == 2:
            key = cols[0].get_text(strip=True)
            value = cols[1].get_text(strip=True)
            specs[key] = value

    return price_text, specs


# --- Tìm sản phẩm trên Google ---
def search_products(query):
    url = "https://serpapi.com/search"
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERPAPI_KEY
    }

    data = requests.get(url, params=params).json()
    results = []

    if "organic_results" not in data:
        return results

    for r in data["organic_results"]:
        title = r.get("title", "")
        link = r.get("link", "")

        price, specs = scrape_product_info(link)

        results.append({
            "title": title,
            "link": link,
            "price": price,
            "specs": specs
        })

    return results


# --- Tính độ giống nhau ---
def similarity(a, b):
    try:
        return Levenshtein.ratio(a.lower(), b.lower())
    except:
        return 0


# --- Hàm chính tìm sản phẩm tương tự ---
def find_similar_products(product_name, sample_link):
    print("📌 Đang phân tích sản phẩm mẫu...")
    _, sample_specs = scrape_product_info(sample_link)

    print("🔍 Đang tìm sản phẩm tương tự trên Google...")
    results = search_products(product_name)

    for item in results:
        score_name = similarity(product_name, item["title"])
        score_specs = 0

        if sample_specs and item["specs"]:
            common_keys = set(sample_specs.keys()) & set(item["specs"].keys())
            if common_keys:
                score_specs = len(common_keys) / max(len(sample_specs), 1)

        item["similarity"] = round(score_name * 0.7 + score_specs * 0.3, 3)

    results.sort(key=lambda x: x["similarity"], reverse=True)

    return results


# --- Chạy chương trình ---
if __name__ == "__main__":
    product_name = input("Nhập tên sản phẩm: ").strip()
    sample_link = input("Nhập link sản phẩm mẫu: ").strip()

    results = find_similar_products(product_name, sample_link)

    # Tạo bảng xuất ra
    table_data = []
    for i, r in enumerate(results, start=1):
        table_data.append([
            i,
            r["title"],
            r["price"],
            r["similarity"],
            r["link"]
        ])

    print("\n========== 📊 DANH SÁCH SẢN PHẨM TƯƠNG TỰ 📊 ==========")
    print(tabulate(
        table_data,
        headers=["STT", "Tên sản phẩm", "Giá", "Độ giống", "Link"],
        tablefmt="grid",
        maxcolwidths=[5, 40, 15, 10, 50]
    ))
