import redis 
import json 
import threading 

r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

"""
This pattern is more suitable for read heavy operation, it costs write
latency since we are writing the same data to 2 databases, but it optimises 
read latency for new keys

The write method can improved by using multi-threading. Simultaneously write the
data to both primary database and cache database
"""

def write_through_update(user_id: str, data: dict):
    """
    In write through pattern, every write goes through the cache. 
    We write the new data to cache as well as the primary database
    This avoids the cache miss for the new keys while reading
    """
    cache_key = f"user:{user_id}"
    
    db_query_update(user_id, data)
    
    r.setex(cache_key, 300, json.dumps(data))
    
def write_through_update_optimised(user_id: str, data:dict):
    db_query_update(user_id, data)
    
    def update_cache():
        cache_key = f"user:{user_id}"
        r.setex(cache_key, 300, json.dumps(data))
    
    threading.Thread(target=update_cache, daemon=True).start()
    
    
def write_through_read(user_id: str) -> dict:
    """
    The read method remains the same, check through cache first and then 
    check in the database
    """
    cache_key = f"user:{user_id}"
    cached = r.get(cache_key)

    if cached:
        return json.loads(cached)

    user = db_query_user(user_id)

    r.setex(cache_key, 300, json.dumps(user))