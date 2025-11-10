"""
RQ Scheduler Worker

Runs the RQ-Scheduler process to handle scheduled jobs.

Usage:
    python scheduler_worker.py
"""

import os
import sys
import logging
from rq_scheduler import Scheduler
from services.job_executor import redis_conn

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Run the scheduler worker."""
    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    
    logger.info("=" * 60)
    logger.info("RQ Scheduler Starting")
    logger.info("=" * 60)
    
    # Check Redis connection
    if not redis_conn:
        logger.error("✗ Redis connection not available")
        logger.error("✗ Cannot start scheduler")
        sys.exit(1)
    
    try:
        redis_conn.ping()
        logger.info("✓ Redis connected")
    except Exception as e:
        logger.error(f"✗ Redis connection failed: {e}")
        sys.exit(1)
    
    # Create scheduler
    try:
        scheduler = Scheduler(connection=redis_conn)
        logger.info("✓ Scheduler initialized")
    except Exception as e:
        logger.error(f"✗ Failed to initialize scheduler: {e}")
        sys.exit(1)
    
    # Load job registry to ensure jobs are registered
    try:
        from jobs.registry import job_registry
        job_types = job_registry.list_jobs()
        logger.info(f"✓ Loaded {len(job_types)} job types: {', '.join(job_types)}")
    except Exception as e:
        logger.error(f"✗ Failed to load job registry: {e}")
        sys.exit(1)
    
    logger.info("=" * 60)
    logger.info("Scheduler running. Press Ctrl+C to exit.")
    logger.info("=" * 60)
    
    # Run the scheduler
    try:
        scheduler.run()
    except KeyboardInterrupt:
        logger.info("\n✓ Scheduler stopped by user")
    except Exception as e:
        logger.error(f"✗ Scheduler error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
