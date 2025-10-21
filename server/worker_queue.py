import redis
import json
from typing import Dict, Any
from .config import get_settings

settings = get_settings()

# Redis client for queue operations
redis_client = redis.from_url(settings.redis_url)

def enqueue_scan_job(job_data: Dict[str, Any]) -> str:
    """Enqueue a scan job for worker processing"""
    
    job_json = json.dumps(job_data)
    
    # Push to Redis list (FIFO queue)
    queue_name = "kohp:scan_jobs"
    redis_client.lpush(queue_name, job_json)
    
    # Also set job status
    status_key = f"kohp:job_status:{job_data['run_id']}"
    redis_client.hset(status_key, mapping={
        "status": "queued",
        "progress": "0",
        "created_at": str(job_data.get('created_at', '')),
        "job_data": job_json
    })
    redis_client.expire(status_key, 86400)  # 24 hours TTL
    
    return job_data['run_id']

def get_job_status(run_id: str) -> Dict[str, Any]:
    """Get job status from Redis"""
    
    status_key = f"kohp:job_status:{run_id}"
    status_data = redis_client.hgetall(status_key)
    
    if not status_data:
        return {"status": "not_found"}
    
    return {
        "status": status_data.get(b"status", b"unknown").decode(),
        "progress": int(status_data.get(b"progress", b"0").decode()),
        "created_at": status_data.get(b"created_at", b"").decode(),
        "started_at": status_data.get(b"started_at", b"").decode(),
        "completed_at": status_data.get(b"completed_at", b"").decode(),
        "error_message": status_data.get(b"error_message", b"").decode()
    }

def update_job_status(
    run_id: str, 
    status: str, 
    progress: int = None,
    error_message: str = None
):
    """Update job status in Redis"""
    
    status_key = f"kohp:job_status:{run_id}"
    update_data = {"status": status}
    
    if progress is not None:
        update_data["progress"] = str(progress)
    
    if error_message:
        update_data["error_message"] = error_message
    
    if status == "running":
        update_data["started_at"] = str(datetime.utcnow())
    elif status in ["completed", "failed", "cancelled"]:
        update_data["completed_at"] = str(datetime.utcnow())
    
    redis_client.hset(status_key, mapping=update_data)

def get_next_job() -> Dict[str, Any]:
    """Get the next job from the queue (blocking)"""
    
    queue_name = "kohp:scan_jobs"
    
    # Blocking pop from right (FIFO)
    result = redis_client.brpop(queue_name, timeout=30)
    
    if result:
        _, job_json = result
        return json.loads(job_json.decode())
    
    return None