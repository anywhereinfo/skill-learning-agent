from googlesearch import search
from typing import List
from langchain_core.tools import tool

@tool
def search_web(query: str, max_results: int = 5) -> List[str]:
    """
    Search google and return a list of URLs.
    
    Args:
        query: The search string.
        max_results: Max number of links to return.
        
    Returns:
        List of URL strings.
    """
    try:
        # googlesearch-python 1.x uses num_results
        results = search(query, num_results=max_results)
        return list(results)
    except Exception as e:
        print(f"Error searching web: {e}")
        return []

if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "latest AI news"
    print(f"Searching for: {query}")
    urls = search_web(query)
    for url in urls:
        print(url)
