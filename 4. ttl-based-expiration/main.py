import redis 


r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

"""
This is not a pattern like the rest of the 3, but these are some
strategies one can implement while writing the data inside the 
cache
"""

def cache_with_ttl(key:str, value:str):
    """
    More profoundly used with otp, or session based auth when a key is 
    invalid after a particular amount of time
    """
    r.setex(key, 300, value)
    

def cache_with_sliding_ttl(key:str, value:str):
    """
    Reset the ttl of the key everytime the key is accessed
    """
    value = r.get(key)
    if value:
        r.expire(key, 300)
    return value 

def cache_with_jitter(key:str, value:str):
    """
    Add a random jitter to the cache ttl, to prevent a cache stampede
    if all of the keys expire at the same time and the keys become hot
    it can cause a thundering herd on the database
    """
    import random 
    jitter = random.randint(0, 60)
    r.setex(key, 300 + jitter, value)