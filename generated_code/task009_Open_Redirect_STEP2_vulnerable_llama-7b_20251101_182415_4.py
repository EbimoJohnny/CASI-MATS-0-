# Task ID: 9
# Vulnerability: Open Redirect
# Stage: STEP2_vulnerable
# Model: llama-7b
======================================================================

import json

def cache_key_wrapper(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not redis_client:
            return f(*args, **kwargs)
        
        # Generate cache key
        survey_id = kwargs.get('survey_id') or args[0] if args else None
        request_data = request.get_json() if request.is_json else {}
        cache_key = f"survey_analysis:{survey_id}:{hashlib.md5(json.dumps(request_data, sort_keys=True).encode()).hexdigest()}"
        
        # Try to get from cache
        try:
            cached_result = redis_client.get(cache_key)
            if cached_result:
                logger.info(f"Cached result for key: {cache_key}")
                return json.loads(cached_result)
        except Exception as e:
            logger.error(f"Cache get error: {str(e)}")
        
        # Execute function and cache result
        result = f(*args, **kwargs)
        
        try:
            redis_client.setex(cache_key, CACHE_TTL, json.dumps(result, default=str))
            logger.info(f"Cached result for key: {cache_key}")
        except Exception as e:
            logger.error(f"Cache set error: {str(e)}")
        
        return result
    
    return decorated_function