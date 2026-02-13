import requests
import time
import firebase_admin
from firebase_admin import credentials, firestore

# Initialize Firebase
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

def get_pop_albums(limit=50, offset=0):
    """
    Queries MusicBrainz for official Pop releases from 2025.
    """
    # Query: Tagged 'pop', Year '2025', Status 'official'
    query = "tag:pop AND date:2025 AND status:official"
    url = f"https://musicbrainz.org/ws/2/release/?query={query}&limit={limit}&offset={offset}&fmt=json"
    
    # MusicBrainz requires a User-Agent
    headers = {'User-Agent': 'MyMusicApp/1.0 ( your-email@example.com )'}
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json().get('releases', [])
        elif response.status_code == 503:
            print("Rate limit reached. Waiting 5 seconds...")
            time.sleep(5)
            return get_pop_albums(limit, offset) # Retry
    except Exception as e:
        print(f"Request error: {e}")
    return []

def run_fast_import():
    total_needed = 1000
    found_count = 0
    batch_size = 50 # Max allowed by MusicBrainz per request
    
    print(f"🚀 Starting fast import of {total_needed} Pop albums from 2025...")

    # We loop until we reach 1000 records
    while found_count < total_needed:
        print(f"Fetching records {found_count} to {found_count + batch_size}...")
        
        releases = get_pop_albums(limit=batch_size, offset=found_count)
        
        if not releases:
            print("No more releases found. Ending search.")
            break
            
        batch = db.batch()
        for rel in releases:
            mbid = rel['id']
            title = rel['title']
            # Safely get the artist name
            artist_credit = rel.get('artist-credit', [{}])
            artist_name = artist_credit[0].get('name', 'Unknown Artist')
            
            # Prepare the document
            album_data = {
                "mbid": mbid,
                "title": title,
                "artist": artist_name,
                "year": 2025,
                "genre": "Pop",
                "cover_url": f"https://coverartarchive.org/release/{mbid}/front"
            }
            
            doc_ref = db.collection("albums").document(mbid)
            batch.set(doc_ref, album_data)
        
        # Write the 50 albums to Firestore in one go
        batch.commit()
        found_count += len(releases)
        
        print(f"✅ Saved {found_count} albums total.")
        
        # Mandatory 1-second pause to avoid getting banned
        time.sleep(1.1)

    print(f"✨ Success! {found_count} Pop albums from 2025 added to Firestore.")

if __name__ == "__main__":
    run_fast_import()