"""
Attackers deliberately query non-existent data, as a result
the data is not found in the cache and the request reaches to the
primary database. A lot of request for non-existent data can 
overwhelm our primary database, to prevent that we cache the non-existent
data with a NULL value with a compartively shorter TTL

The advantage of this approach is that it reduces the non-existent queries 
to the primary database and is relatively easier to implement

The disadvantage of this approach is that it consumes memory since we are
caching the non-existent key in our cache database
"""

import redis
import json
from typing import Optional 

class NullCache():
    def __init__(self):
        self.redis_client = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)
        self.null_cache = 60
        self.normal_cache = 60 * 60
    
    def get_user(self, user_id: str) -> Optional[dict]:
        # check the cache first
        cache_key = f"user:{user_id}"

        cached = self.redis_client.get(cache_key)

        if cached is not None:
            if cached == b"NULL":
                return None 
            return json.loads(cached)
        
        
        user = self.query_database(user_id)
        
        if user is None:
            self.redis_client.setex(cache_key, self.null_cache, "NULL")
        else:
            self.redis_client.setex(cache_key, self.normal_cache, json.dumps(user))