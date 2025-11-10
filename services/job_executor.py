"""
Job Executor Service

Manages Redis connection, RQ queue, and job execution.
"""

import os
import logging
import redis
from rq import Queue
from rq.job import Job
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# Redis connection parameters
REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
REDIS_DB = int(os.getenv('REDIS_DB', 0))

# Initialize Redis connection
redis_conn = None
job_queue = None

try:
    redis_conn = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        decode_responses=False,
        socket_connect_timeout=5,
        socket_timeout=5
    )
    redis_conn.ping()
    logger.info(f"✓ Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
    
    # Initialize RQ Queue
    job_queue = Queue('default', connection=redis_conn)
    logger.info(f"✓ Job queue initialized")
    
except Exception as e:
    logger.error(f"✗ Failed to connect to Redis: {e}")
    redis_conn = None
    job_queue = None


def submit_job(job_type: str, parameters: Dict[str, Any], auth_method: str = 'unknown') -> Optional[Job]:
    """
    Submit a job to the queue.
    
    Args:
        job_type: Type of job to execute
        parameters: Job parameters
        auth_method: Authentication method used
    
    Returns:
        Job object if successful, None otherwise
    
    Raises:
        ValueError: If job_type is invalid
        RuntimeError: If queue is not available
    """
    if not job_queue:
        raise RuntimeError("Job queue not initialized. Check Redis connection.")
    
    # Get job function from registry
    from jobs.registry import job_registry
    
    try:
        job_func = job_registry.get_job(job_type)
    except ValueError as e:
        logger.error(f"Invalid job type: {job_type}")
        raise
    
    # Enqueue job
    job = job_queue.enqueue(
        job_func,
        parameters,
        job_timeout='1h',
        result_ttl=86400,  # Keep results for 24 hours
        failure_ttl=86400   # Keep failed jobs for 24 hours
    )
    
    # Store job metadata
    job.meta['job_type'] = job_type
    job.meta['parameters'] = parameters
    job.meta['submitted_by'] = auth_method
    from datetime import datetime
    job.meta['submitted_at'] = datetime.utcnow().isoformat() + "Z"
    job.save_meta()
    
    logger.info(f"✓ Job {job.id} queued: {job_type}")
    
    return job


def get_job(job_id: str) -> Optional[Job]:
    """
    Fetch a job from the queue by ID.
    
    Args:
        job_id: The job ID to fetch
    
    Returns:
        Job object or None if not found
    """
    if not redis_conn:
        logger.error("Redis connection not available")
        return None
    
    try:
        return Job.fetch(job_id, connection=redis_conn)
    except Exception as e:
        logger.error(f"Error fetching job {job_id}: {e}")
        return None


def get_job_status(job_id: str) -> Optional[Dict[str, Any]]:
    """
    Get the status of a job.
    
    Args:
        job_id: The job ID to query
    
    Returns:
        Dictionary with job status information or None if not found
    """
    job = get_job(job_id)
    
    if not job:
        return None
    
    response = {
        "job_id": job_id,
        "status": job.get_status(),
        "job_type": job.meta.get('job_type'),
        "created_at": job.created_at.isoformat() + "Z" if job.created_at else None,
        "started_at": job.started_at.isoformat() + "Z" if job.started_at else None,
        "ended_at": job.ended_at.isoformat() + "Z" if job.ended_at else None
    }
    
    # Add progress if available
    if 'progress' in job.meta:
        response["progress"] = job.meta['progress']
    
    # Add result if completed
    if job.is_finished:
        response["result"] = job.result
    
    # Add error if failed
    if job.is_failed:
        response["error"] = str(job.exc_info) if job.exc_info else "Unknown error"
    
    return response


def get_queue_info() -> Dict[str, Any]:
    """
    Get information about the job queue.
    
    Returns:
        Dictionary with queue statistics
    """
    if not job_queue:
        return {
            "available": False,
            "error": "Queue not initialized"
        }
    
    try:
        return {
            "available": True,
            "queued_jobs": len(job_queue),
            "failed_jobs": len(job_queue.failed_job_registry),
            "finished_jobs": len(job_queue.finished_job_registry),
            "started_jobs": len(job_queue.started_job_registry)
        }
    except Exception as e:
        logger.error(f"Error getting queue info: {e}")
        return {
            "available": False,
            "error": str(e)
        }


def cancel_job(job_id: str) -> bool:
    """
    Cancel a queued or running job.
    
    Args:
        job_id: The job ID to cancel
    
    Returns:
        True if successful, False otherwise
    """
    job = get_job(job_id)
    
    if not job:
        return False
    
    try:
        job.cancel()
        logger.info(f"✓ Job {job_id} cancelled")
        return True
    except Exception as e:
        logger.error(f"✗ Error cancelling job {job_id}: {e}")
        return False


def requeue_job(job_id: str) -> Optional[Job]:
    """
    Requeue a failed job.
    
    Args:
        job_id: The job ID to requeue
    
    Returns:
        New job object if successful, None otherwise
    """
    job = get_job(job_id)
    
    if not job:
        return None
    
    try:
        job.requeue()
        logger.info(f"✓ Job {job_id} requeued")
        return job
    except Exception as e:
        logger.error(f"✗ Error requeuing job {job_id}: {e}")
        return None
