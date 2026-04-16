import threading 
import time 
import redis 
import json 


r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)
write_buffer = []
buffer_lock = threading.Lock()

def write_back_update(user_id: str, data:dict):
    """
    In write_back update, we update the cache only and 
    a background process/worker syncs the cache db and the primary 
    db. This is a tradeoff between consistency and availability where
    we are choosing availability that our cache will be available all the times
    over consistency that some data might get lost
    """
    cache_key = f"user:{user_id}"
    
    r.setex(cache_key, 300, json.dumps(data))
    
    with buffer_lock:
        write_buffer.append({"user_id":user_id, "data":data})
    

def write_back_read(user_id: str) -> dict:
    cache_key = f"user:{user_id}"
    cached = r.get(cache_key)

    if cached:
        return json.loads(cached)

    user = db_user_query(user_id)
    
    if user:
        r.setex(cache_key, 300, json.dumps(user))
        
    return user 

def flush_writes():
    """
    Background worker that flushes the write to the main database
    every 5 seconds. This reduces main database write operations
    """
    
    while True:
        time.sleep(5)
        with buffer_lock:
            pending = list(write_buffer)
            write_buffer.clear()
            
        # Perform a batch write to the database
        
        
flush_thread = threading.Thread(target=flush_writes, daemon=True).start()