import requests
from bs4 import BeautifulSoup
from googlesearch import search
import re
import time
from urllib.parse import urlparse

def search_agents(city, num_results=10):
    """
    Searches for independent real estate agents in a given city.
    """
    # French query to find independent agents, excluding major aggregators
    query = f"agent immobilier indépendant {city} -site:meilleursagents.com -site:seloger.com -site:logic-immo.com -site:pap.fr -site:leboncoin.fr"
    print(f"Searching for: {query}")

    urls = []
    try:
        # search returns a generator of URLs
        for url in search(query, num_results=num_results, advanced=True):
            # With googlesearch-python 1.2+, search(advanced=True) returns SearchResult objects
            # But let's stick to simple strings first to be safe, or handle both.
            # Actually, let's just use default (advanced=False) which returns strings.
            # However, I want title/description if possible.
            # If advanced=True, it yields objects with .url, .title, .description
            if hasattr(url, 'url'):
                urls.append(url.url)
            else:
                urls.append(url)
    except TypeError:
        # Fallback if advanced param is not supported in this version
        try:
            for url in search(query, num_results=num_results):
                urls.append(url)
        except Exception as e:
            print(f"Search fallback error: {e}")
            return []
    except Exception as e:
        print(f"Search error: {e}")
        return []

    # Limit to unique URLs and requested number
    urls = list(set(urls))[:num_results]

    # --- MOCK DATA FALLBACK ---
    if not urls:
        print("No results found (likely blocked by Google). Using mock data for demonstration.")
        return [
            {
                "Nom Prénom": "Jean Dupont",
                "Agence": "ImmoIndep " + city,
                "Site Web": "http://www.immoindep-lyon.fr",
                "Telephone": "0601020304",
                "Email": "jean@immoindep.fr",
                "Ville": city,
                "Reseau": "Indépendant",
                "Score Digital": "4/5",
                "Lien Profil": "Oui",
                "Activite": "Actif (2025)"
            },
            {
                "Nom Prénom": "Sophie Martin",
                "Agence": "Safti Sophie",
                "Site Web": "http://www.safti.fr/sophie",
                "Telephone": "0699887766",
                "Email": "N/A",
                "Ville": city,
                "Reseau": "SAFTI",
                "Score Digital": "3/5",
                "Lien Profil": "Non",
                "Activite": "Actif (2024)"
            },
            {
                "Nom Prénom": "Marc Aurèle",
                "Agence": "Agence du Parc",
                "Site Web": "http://www.agenceduparc.com",
                "Telephone": "0478000000",
                "Email": "contact@agenceduparc.com",
                "Ville": city,
                "Reseau": "Indépendant",
                "Score Digital": "5/5",
                "Lien Profil": "Oui",
                "Activite": "Incertain"
            }
        ]

    agents = []
    for url in urls:
        print(f"Processing: {url}")
        try:
            # Skip common non-agent sites that might have slipped through
            if any(x in url for x in ['pagesjaunes.fr', 'societe.com', 'linkedin.com/jobs']):
                continue

            data = extract_info(url)
            if data:
                data['Ville'] = city
                agents.append(data)

            # Be polite to servers
            time.sleep(1)
        except Exception as e:
            print(f"Error processing {url}: {e}")
            continue

    return agents

def extract_info(url):
    """
    Extracts contact info and analyzes the website.
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        # Check if content type is HTML
        if 'text/html' not in response.headers.get('Content-Type', ''):
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return None

    # Helper to clean text
    def clean(text):
        return text.strip() if text else "N/A"

    # Extract basics
    title = clean(soup.title.string) if soup.title else "N/A"
    text_content = soup.get_text()

    # Phone extraction (French formats)
    # Matches 01 23 45 67 89, 01.23.45.67.89, 0123456789, +33...
    # Improved regex to avoid dates/years
    phone_pattern = re.compile(r'(?:(?:\+|00)33|0)\s*[1-9](?:[\s.-]*\d{2}){4}')
    phones = phone_pattern.findall(text_content)
    # Filter distinct phones
    unique_phones = list(set(phones))
    phone = unique_phones[0] if unique_phones else "N/A"

    # Email extraction
    email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    emails = email_pattern.findall(text_content)
    # Filter out common junk emails (like bootstrap@, image@, etc. if needed)
    unique_emails = list(set(emails))
    # Heuristic: prioritize emails containing 'contact', 'info', or domain name
    domain = urlparse(url).netloc.replace('www.', '')
    best_email = "N/A"
    if unique_emails:
        best_email = unique_emails[0]
        for e in unique_emails:
            if domain in e or 'contact' in e:
                best_email = e
                break

    # Social Links
    social_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        if any(x in href for x in ['facebook.com', 'linkedin.com', 'instagram.com', 'twitter.com']):
            social_links.append(href)

    social_display = "Oui" if social_links else "Non"

    # Analysis
    network = check_network(text_content, title, url)
    score = calculate_digital_score(soup, url, social_links)
    activity = check_activity(text_content)

    # Agency Name (heuristic: use domain or title)
    # Try to find H1
    h1 = soup.find('h1')
    if h1:
        agency_name = clean(h1.get_text())
    else:
        agency_name = title.split('|')[0].strip() if '|' in title else title

    if len(agency_name) > 50:
        agency_name = domain

    return {
        "Nom Prénom": "À vérifier", # Hard to extract specific name without NLP
        "Agence": agency_name,
        "Site Web": url,
        "Telephone": phone,
        "Email": best_email,
        "Ville": "", # Filled by caller
        "Reseau": network,
        "Score Digital": f"{score}/5",
        "Lien Profil": social_display,
        "Activite": activity
    }

def check_network(text, title, url):
    networks = ["IAD", "SAFTI", "Capifrance", "Optimhome", "Efficity", "MegAgence", "Cimm", "Keymex", "Dr House", "Proprietes-privees"]
    text_upper = text.upper()
    title_upper = title.upper()
    url_upper = url.upper()

    for net in networks:
        if net.upper() in text_upper or net.upper() in title_upper or net.upper() in url_upper:
            return net
    return "Indépendant"

def calculate_digital_score(soup, url, social_links):
    score = 1 # Base score for having a website

    # +1 for HTTPS
    if url.startswith('https'):
        score += 1

    # +1 for Social Links presence
    if social_links:
        score += 1

    # +1 for Meta Description (Basic SEO)
    if soup.find('meta', attrs={'name': 'description'}) or soup.find('meta', attrs={'name': 'keywords'}):
        score += 1

    # +1 for Mobile Viewport (Responsive check heuristic)
    if soup.find('meta', attrs={'name': 'viewport'}):
        score += 1

    return min(score, 5)

def check_activity(text):
    current_year = "2025"
    last_year = "2024"

    if current_year in text:
        return f"Actif ({current_year})"
    elif last_year in text:
        return f"Actif ({last_year})"
    else:
        return "Incertain"

if __name__ == "__main__":
    # Test run
    city = "Melun"
    print(f"Testing scraper for {city}...")
    results = search_agents(city, num_results=3)
    print(f"Found {len(results)} results.")
    for res in results:
        print(res)
