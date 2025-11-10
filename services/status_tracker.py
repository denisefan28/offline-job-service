"""
Status Tracker Service

Tracks job status and system health.
"""

import logging
from datetime import datetime
from typing import Dict, Any
from services.job_executor import redis_conn, get_queue_info

logger = logging.getLogger(__name__)


def get_health_status() -> Dict[str, Any]:
    """
    Get overall system health status.
    
    Returns:
        Dictionary with health information for all services
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "services": {},
        "version": "1.0.0"
    }
    
    # Check Redis connection
    try:
        if redis_conn:
            redis_conn.ping()
            health_status["services"]["redis"] = "connected"
        else:
            health_status["services"]["redis"] = "disconnected"
            health_status["status"] = "unhealthy"
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        health_status["services"]["redis"] = "error"
        health_status["status"] = "unhealthy"
    
    # Check worker count
    try:
        if redis_conn:
            workers = redis_conn.scard('rq:workers')
            health_status["services"]["workers"] = int(workers)
            if workers == 0:
                health_status["status"] = "degraded"
        else:
            health_status["services"]["workers"] = 0
            health_status["status"] = "unhealthy"
    except Exception as e:
        logger.error(f"Worker count check failed: {e}")
        health_status["services"]["workers"] = "unknown"
    
    # Check scheduler
    try:
        from services.schedule_manager import scheduler
        if scheduler:
            health_status["services"]["scheduler"] = "running"
        else:
            health_status["services"]["scheduler"] = "not_initialized"
            if health_status["status"] == "healthy":
                health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Scheduler check failed: {e}")
        health_status["services"]["scheduler"] = "error"
    
    # Check job queue
    try:
        queue_info = get_queue_info()
        if queue_info.get("available"):
            health_status["services"]["queued_jobs"] = queue_info.get("queued_jobs", 0)
        else:
            health_status["services"]["queued_jobs"] = "unknown"
    except Exception as e:
        logger.error(f"Job queue check failed: {e}")
        health_status["services"]["queued_jobs"] = "unknown"
    
    return health_status


def get_system_metrics() -> Dict[str, Any]:
    """
    Get detailed system metrics.
    
    Returns:
        Dictionary with system performance metrics
    """
    metrics = {
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    # Queue metrics
    queue_info = get_queue_info()
    metrics["queue"] = queue_info
    
    # Worker metrics
    try:
        if redis_conn:
            metrics["workers"] = {
                "count": int(redis_conn.scard('rq:workers')),
                "active": list(redis_conn.smembers('rq:workers'))
            }
    except Exception as e:
        logger.error(f"Error getting worker metrics: {e}")
        metrics["workers"] = {"error": str(e)}
    
    # Scheduler metrics
    try:
        from services.schedule_manager import get_scheduler_info
        metrics["scheduler"] = get_scheduler_info()
    except Exception as e:
        logger.error(f"Error getting scheduler metrics: {e}")
        metrics["scheduler"] = {"error": str(e)}
    
    return metrics
