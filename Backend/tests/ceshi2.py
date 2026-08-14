import os
import requests
from typing import List, Optional, Dict
from dotenv import load_dotenv

load_dotenv()

def search(query: str, num_results: Optional[int] = None) -> List[Dict]:
    """调用 SerpAPI 进行联网搜索"""
    serpapi_key = os.getenv('SERPAPI_KEY')
    if not serpapi_key:
        raise ValueError('SERPAPI_KEY 未设置')

    num = num_results or int(os.getenv('SEARCH_RESULT_COUNT', '5'))

    params = {
        'q': query,
        'api_key': serpapi_key,
        'num': num,
        'engine': 'google',
    }

    resp = requests.get('https://serpapi.com/search', params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    return [
        {
            'title': item.get('title'),
            'link': item.get('link'),
            'snippet': item.get('snippet'),
        }
        for item in data.get('organic_results', [])
    ]


if __name__ == '__main__':
    results = search('Python 编程')
    for r in results:
        print(f"- {r['title']}")
        print(f"  {r['link']}")
        print(f"  {r['snippet']}\n")
