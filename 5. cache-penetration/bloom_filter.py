"""
The only problem with using a null cache strategy for handling cache 
invalidation is that it consumes space, at massive scale like 1B we 
need a space optimised approach, so we use bloomfilters
"""


import redis 
from typing import Optional
from bitarray import bitarray 
import math 
import mmh3 
import json 

class BloomFilter:
    def __init__(self, capacity: int, error_rate: float):
        self.capacity = capacity
        self.error_rate = error_rate
        self.bit_array_size = self._get_size(capacity, error_rate)
        self.hash_count = self._get_hash_count(self.bit_array_size, capacity)
        self.bit_array = bitarray(self.bit_array_size)
        self.bit_array.setall(0)
        self.redis_client = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

    def _get_size(self, n: int, p: float) -> int:
        return int(-(n * math.log(p)) / (math.log(2) ** 2))
    
    def _get_hash_count(self, m: int, n: int) -> int:
        return int((m / n) * math.log(2))
    
    def add(self, item: str):
        for i in range(self.hash_count):
            index = mmh3.hash(item, i) % self.bit_array_size
            self.bit_array[index] = 1
            
        # Storing the bits in redis for persistence
        self.redis_client.setbit(f"bloom_filter", index, 1)

    def contains(self, item: str) -> bool:
        for i in range(self.hash_count):
            index = mmh3.hash(item, i) % self.bit_array_size
            if self.redis_client.getbit(f"bloom_filter", index):
                return False 
            
        return True 
    

class UserServiceWithBloom:
    def __init__(self):
        self.redis_client = redis.Redis(host="localhost", port=6379, db=1, decode_responses=True)
        self.bloom_filter = BloomFilter(capacity=100000, error_rate=0.01)
        self.initialize_bloom_filter()

    def initialize_bloom_filter(self):
        # Populate the bloom filter with existing userIds
        existing_user_id = self.get_all_user_ids_from_db()
        for user_id in existing_user_id:
            self.bloom_filter.add(str(user_id))

    def get_user(self, user_id: str) -> Optional[dict]:
        # Check in the bloom filter first
        if not self.bloom_filter.contains(user_id):
            return None # Definitely doens't exist in the database

        # Might exist in the database
        # This is a scenario of fall postive, there could be a chance
        # that the key doesn't exist, but bloom_filter will say it exist
        
        
        cache_key = f"user:{user_id}"
        cached_data = self.redis_client.get(cache_key)
        if cached_data:
            return json.loads(cached_data)
        
        user = self.get_user_from_db(user_id)
        if user is not None:
            # Add the data in cache
            self.redis_client.setex(cache_key, 300, json.dumps(user))            
            # Mark the data as present in bloom filter
            self.bloom_filter.add(user_id)

            return user
        else:
            return None 
