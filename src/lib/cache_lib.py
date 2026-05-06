import redis

from config import settings

redis_conn = redis.Redis(
    host=settings.CACHE_HOST,
    port=settings.CACHE_PORT,
    db=0
)