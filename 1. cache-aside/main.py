import redis
import json 

"""
The tradeoffs with this pattern is when the keys expires we are doing 3 hops
checking the cache -> fetching the data from primary db -> updating the cache
if the data changes frequently, we will encounter a lot of cache hits and possibly 
lead to a cache stampede -> Thundering herd client problem

How do you handle the cache miss in this pattern?

"""

# Create a redis connection
r = redis.Redis(host="localhost",port=6379, db=0, decode_responses=True)

def get_user(user_id: str) -> dict:
    """
    The cache aside pattern is responsoble for checking the cache first
    then updating the cache from the database, if there's a miss
    """
    
    cache_key = f"user:{user_id}"
    cached = r.get(cache_key)
    
    if cached:
        return json.loads(cached)
    
    user = db_on_query(user_id)
    
    if user:
        r.setex(cache_key, 300, json.dumps(user))
    
    return user  

def update_user(user_id: str, data: dict):
    """
    On write update the database and invalidate the cache
    the new value will get repopulated at the time of fetching
    """
    db_update_user(user_id, data)

    cache_key = f"user:{user_id}"
    r.delete(cache_key)